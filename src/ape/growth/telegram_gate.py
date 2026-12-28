"""Telegram Şef Onay Kapısı — APE Holding ortak modülü (sıfır emoji, fail-closed).

Güvenlik:
  - `TELEGRAM_BOT_TOKEN` ve `TELEGRAM_CHAT_ID` yoksa `SocialAdapterError` yükseltilir.
  - Gelen her `callback_query`, `allowed_chat_id` ile tam string eşleşmesi olmadan
    işleme alınmaz; veritabanına kesinlikle dokunulmaz.
  - B2B erişim paketi veya sosyal medya gönderisi Şef onayı olmadan yayınlanmaz.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ape.growth.adapters.base import SocialAdapterError, http_request
from ape.growth.db import (
    approve_post,
    defer_post,
    get_bot_state,
    get_post,
    reject_post,
    save_telegram_message_id,
    set_bot_state,
    validate_media_path,
)
from ape.growth.env_loader import load_env_from_file

TRT_TZ = timezone(timedelta(hours=3))
TELEGRAM_OFFSET_KEY = "telegram_last_update_id"
MAX_TELEGRAM_MEDIA_BYTES = 49 * 1024 * 1024
logger = logging.getLogger("APETelegramGate")


def get_telegram_config(env_file: Path | None = None) -> tuple[str, str]:
    """Telegram bot token ve yetkili chat ID değerlerini okur (fail-closed)."""
    token = load_env_from_file(env_file, "TELEGRAM_BOT_TOKEN", fallback_os_env=True).strip()
    chat_id = load_env_from_file(env_file, "TELEGRAM_CHAT_ID", fallback_os_env=True).strip()
    if not token or not chat_id:
        raise SocialAdapterError(
            "TELEGRAM_BOT_TOKEN veya TELEGRAM_CHAT_ID tanımlı değil.",
            code="TELEGRAM_NOT_CONFIGURED",
            platform="telegram",
            retryable=False,
        )
    return token, chat_id


def _api_url(bot_token: str, method: str) -> str:
    return f"https://api.telegram.org/bot{bot_token}/{method}"


def _format_trt(iso_utc: str) -> str:
    raw = iso_utc.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(TRT_TZ).strftime("%d.%m.%Y %H:%M TRT")


def _build_approval_keyboard(post_id: int) -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": "Onayla ve Planla", "callback_data": f"approve:{post_id}"},
                {"text": "+2 Saat Ertele", "callback_data": f"defer:{post_id}"},
            ],
            [{"text": "Reddet", "callback_data": f"reject:{post_id}"}],
        ]
    }


def _build_approval_text(post: dict[str, Any]) -> str:
    trt_time = _format_trt(str(post["scheduled_at_utc"]))
    caption_preview = str(post["caption_with_utm"])
    if len(caption_preview) > 650:
        caption_preview = caption_preview[:647] + "..."
    return (
        f"Şef Onayı Bekleyen İçerik (#{post['id']})\n"
        f"Platform: {post['platform']} · Slug: {post['slug']}\n"
        f"Planlanan Zaman: {trt_time}\n"
        f"Başlık: {post['title']}\n\n"
        f"Açıklama ve UTM:\n{caption_preview}"
    )


def _encode_multipart(
    fields: dict[str, str],
    file_field: str,
    file_path: Path,
) -> tuple[bytes, str]:
    boundary = f"----ApeSocial{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    file_bytes = file_path.read_bytes()
    safe_name = file_path.name.replace('"', "")
    chunks.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{file_field}"; filename="{safe_name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode()
    )
    chunks.append(file_bytes)
    chunks.append(f"\r\n--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def telegram_json_call(
    bot_token: str,
    method: str,
    payload: dict[str, Any],
    *,
    opener: Callable[..., Any] | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    resp = http_request(
        _api_url(bot_token, method),
        method="POST",
        headers={"Content-Type": "application/json"},
        data=json.dumps(payload).encode("utf-8"),
        timeout=timeout,
        platform="telegram",
        opener=opener,
    )
    parsed = resp.json(platform="telegram")
    if not parsed.get("ok"):
        raise SocialAdapterError(
            f"Telegram API {method} başarısız: {parsed.get('description', 'ok=false')}",
            code="TELEGRAM_API_ERROR",
            platform="telegram",
            retryable=False,
            detail=json.dumps(parsed),
        )
    return parsed


def send_approval_request(
    db_path: Path,
    post_id: int,
    *,
    workspace_dir: Path | None = None,
    env_file: Path | None = None,
    bot_token: str | None = None,
    chat_id: str | None = None,
    send_media: bool = True,
    opener: Callable[..., Any] | None = None,
) -> int:
    """`PENDING_CHEF_APPROVAL` kaydı için Şef'e inline butonlu onay mesajı gönderir."""
    post = get_post(db_path, post_id)
    if post is None:
        raise ValueError(f"Kayıt bulunamadı: id={post_id}")
    if post["status"] != "PENDING_CHEF_APPROVAL":
        raise ValueError(
            f"Onay mesajı yalnızca PENDING_CHEF_APPROVAL için gönderilebilir (durum: {post['status']})."
        )

    if bot_token and chat_id:
        active_token, active_chat_id = bot_token, chat_id
    else:
        active_token, active_chat_id = get_telegram_config(env_file)

    text = _build_approval_text(post)
    reply_markup = _build_approval_keyboard(int(post["id"]))

    result_msg: dict[str, Any] | None = None
    if send_media and workspace_dir is not None:
        rel_path = validate_media_path(workspace_dir, str(post["media_path"]))
        abs_path = (Path(workspace_dir).resolve() / rel_path).resolve()
        if abs_path.is_file() and abs_path.stat().st_size <= MAX_TELEGRAM_MEDIA_BYTES:
            suffix = abs_path.suffix.lower()
            if suffix in (".mp4", ".mov", ".m4v"):
                method, field_name = "sendVideo", "video"
            elif suffix in (".jpg", ".jpeg", ".png", ".webp"):
                method, field_name = "sendPhoto", "photo"
            else:
                method, field_name = "", ""
            if method:
                fields = {
                    "chat_id": active_chat_id,
                    "caption": text[:1024],
                    "reply_markup": json.dumps(reply_markup),
                }
                body, content_type = _encode_multipart(fields, field_name, abs_path)
                resp = http_request(
                    _api_url(active_token, method),
                    method="POST",
                    headers={"Content-Type": content_type},
                    data=body,
                    timeout=90.0,
                    platform="telegram",
                    opener=opener,
                )
                parsed = resp.json(platform="telegram")
                if not parsed.get("ok"):
                    raise SocialAdapterError(
                        f"Telegram medya gönderimi başarısız: {parsed.get('description', 'ok=false')}",
                        code="TELEGRAM_MEDIA_ERROR",
                        platform="telegram",
                        retryable=False,
                        detail=json.dumps(parsed),
                    )
                result_msg = parsed.get("result")

    if result_msg is None:
        parsed = telegram_json_call(
            active_token,
            "sendMessage",
            {
                "chat_id": active_chat_id,
                "text": text,
                "disable_web_page_preview": True,
                "reply_markup": reply_markup,
            },
            opener=opener,
        )
        result_msg = parsed.get("result")

    if not isinstance(result_msg, dict) or not isinstance(result_msg.get("message_id"), int):
        raise SocialAdapterError(
            "Telegram yanıtında geçerli message_id bulunamadı.",
            code="TELEGRAM_INVALID_RESULT",
            platform="telegram",
            retryable=False,
        )

    message_id = int(result_msg["message_id"])
    save_telegram_message_id(db_path, int(post["id"]), message_id)
    return message_id


def _is_authorized_callback(callback: dict[str, Any], allowed_chat_id: str) -> bool:
    expected = str(allowed_chat_id).strip()
    if not expected:
        return False
    message = callback.get("message")
    if not isinstance(message, dict):
        return False
    chat = message.get("chat")
    if not isinstance(chat, dict) or chat.get("id") is None:
        return False
    if str(chat["id"]).strip() != expected:
        return False
    if not expected.startswith("-"):
        sender = callback.get("from")
        if not isinstance(sender, dict) or sender.get("id") is None:
            return False
        if str(sender["id"]).strip() != expected:
            return False
    return True


def _answer_and_annotate(
    bot_token: str | None,
    callback: dict[str, Any],
    *,
    answer_text: str,
    status_line: str | None = None,
    opener: Callable[..., Any] | None = None,
) -> list[str]:
    warnings: list[str] = []
    if not bot_token:
        return warnings
    callback_id = callback.get("id")
    if callback_id:
        try:
            telegram_json_call(
                bot_token,
                "answerCallbackQuery",
                {"callback_query_id": str(callback_id), "text": answer_text[:200]},
                opener=opener,
            )
        except SocialAdapterError as exc:
            rec = exc.to_record_text()
            logger.warning("Telegram answerCallbackQuery başarısız: %s", rec)
            warnings.append(rec)
    if status_line:
        message = callback.get("message")
        if isinstance(message, dict) and message.get("chat") and message.get("message_id"):
            chat_id = str(message["chat"]["id"])
            message_id = int(message["message_id"])
            original = str(message.get("text") or message.get("caption") or "").strip()
            new_text = f"{original}\n\n{status_line}".strip()
            method = (
                "editMessageCaption"
                if message.get("caption") is not None and not message.get("text")
                else "editMessageText"
            )
            key = "caption" if method == "editMessageCaption" else "text"
            limit = 1024 if key == "caption" else 4096
            try:
                telegram_json_call(
                    bot_token,
                    method,
                    {
                        "chat_id": chat_id,
                        "message_id": message_id,
                        key: new_text[:limit],
                        "reply_markup": {"inline_keyboard": []},
                    },
                    opener=opener,
                )
            except SocialAdapterError as exc:
                rec = exc.to_record_text()
                logger.warning("Telegram %s başarısız: %s", method, rec)
                warnings.append(rec)
    return warnings


def process_telegram_update(
    db_path: Path,
    update: dict[str, Any],
    *,
    allowed_chat_id: str,
    bot_token: str | None = None,
    opener: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Tek bir Telegram update nesnesini fail-closed yetki kontrolüyle işler."""
    callback = update.get("callback_query")
    if not isinstance(callback, dict):
        return {"handled": False, "reason": "not_callback_query"}

    if not _is_authorized_callback(callback, allowed_chat_id):
        return {"handled": False, "reason": "unauthorized_chat"}

    data = str(callback.get("data") or "").strip()
    if ":" not in data:
        return {"handled": False, "reason": "invalid_callback_data"}
    action, raw_id = data.split(":", 1)
    if not raw_id.isdigit():
        return {"handled": False, "reason": "invalid_post_id"}
    post_id = int(raw_id)

    try:
        if action == "approve":
            updated = approve_post(db_path, post_id, actor="chef_telegram")
            status_line = f"[ONAYLANDI] Planlanan yayın: {_format_trt(str(updated['scheduled_at_utc']))}"
            ui_warnings = _answer_and_annotate(
                bot_token,
                callback,
                answer_text="Onaylandı ve sıraya alındı.",
                status_line=status_line,
                opener=opener,
            )
            return {"handled": True, "action": "approve", "post": updated, "ui_warnings": ui_warnings}

        if action == "defer":
            updated = defer_post(db_path, post_id, hours=2)
            ui_warnings = _answer_and_annotate(
                bot_token,
                callback,
                answer_text=f"2 saat ertelendi -> {_format_trt(str(updated['scheduled_at_utc']))}",
                status_line=f"[ERTELENDI] Yeni zaman: {_format_trt(str(updated['scheduled_at_utc']))}",
                opener=opener,
            )
            return {"handled": True, "action": "defer", "post": updated, "ui_warnings": ui_warnings}

        if action == "reject":
            updated = reject_post(db_path, post_id, reason="Telegram üzerinden Şef tarafından reddedildi.")
            ui_warnings = _answer_and_annotate(
                bot_token,
                callback,
                answer_text="İçerik reddedildi.",
                status_line="[REDDEDILDI] Şef tarafından reddedildi.",
                opener=opener,
            )
            return {"handled": True, "action": "reject", "post": updated, "ui_warnings": ui_warnings}
    except ValueError as exc:
        ui_warnings = _answer_and_annotate(
            bot_token,
            callback,
            answer_text=f"İşlem yapılamadı: {exc}",
            opener=opener,
        )
        return {"handled": False, "reason": f"state_error: {exc}", "ui_warnings": ui_warnings}

    return {"handled": False, "reason": f"unknown_action: {action}"}


def poll_telegram_once(
    db_path: Path,
    *,
    env_file: Path | None = None,
    bot_token: str | None = None,
    allowed_chat_id: str | None = None,
    timeout: int = 20,
    opener: Callable[..., Any] | None = None,
) -> list[dict[str, Any]]:
    """`getUpdates` ile yeni Telegram tıklamalarını çeker, offseti saklar ve işler."""
    if bot_token and allowed_chat_id:
        active_token, active_chat_id = bot_token, allowed_chat_id
    else:
        active_token, active_chat_id = get_telegram_config(env_file)

    last_raw = get_bot_state(db_path, TELEGRAM_OFFSET_KEY)
    payload: dict[str, Any] = {
        "timeout": max(0, min(int(timeout), 50)),
        "allowed_updates": ["callback_query"],
    }
    if last_raw and last_raw.isdigit():
        payload["offset"] = int(last_raw) + 1

    parsed = telegram_json_call(
        active_token,
        "getUpdates",
        payload,
        opener=opener,
        timeout=float(payload["timeout"]) + 15.0,
    )
    updates = parsed.get("result")
    if not isinstance(updates, list):
        raise SocialAdapterError(
            "Telegram getUpdates yanıtında result listesi yok.",
            code="TELEGRAM_INVALID_UPDATES",
            platform="telegram",
            retryable=True,
        )

    results: list[dict[str, Any]] = []
    max_update_id: int | None = int(last_raw) if (last_raw and last_raw.isdigit()) else None
    for item in updates:
        if not isinstance(item, dict):
            continue
        uid = item.get("update_id")
        res = process_telegram_update(
            db_path,
            item,
            allowed_chat_id=active_chat_id,
            bot_token=active_token,
            opener=opener,
        )
        results.append(res)
        if isinstance(uid, int) and (max_update_id is None or uid > max_update_id):
            max_update_id = uid
            set_bot_state(db_path, TELEGRAM_OFFSET_KEY, str(max_update_id))
    return results


def notify_chef_result(
    text: str,
    *,
    env_file: Path | None = None,
    bot_token: str | None = None,
    chat_id: str | None = None,
    reply_markup: dict[str, Any] | None = None,
    opener: Callable[..., Any] | None = None,
) -> int:
    """Yayın sonucu, B2B erişim paketi veya uyarı mesajını Şef'e gönderir."""
    if bot_token and chat_id:
        active_token, active_chat_id = bot_token, chat_id
    else:
        active_token, active_chat_id = get_telegram_config(env_file)
    payload: dict[str, Any] = {
        "chat_id": active_chat_id,
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    parsed = telegram_json_call(active_token, "sendMessage", payload, opener=opener)
    msg = parsed.get("result")
    if not isinstance(msg, dict) or not isinstance(msg.get("message_id"), int):
        raise SocialAdapterError(
            "Telegram bildirim yanıtında message_id yok.",
            code="TELEGRAM_INVALID_RESULT",
            platform="telegram",
            retryable=False,
        )
    return int(msg["message_id"])
