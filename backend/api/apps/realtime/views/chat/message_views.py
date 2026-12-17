"""REST views for messages: history, send, seen, react, edit, delete, pin."""
from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.realtime.dtos import (
    MessageDeleteDTO,
    MessageEditDTO,
    MessageListQueryDTO,
    MessageSendDTO,
    ReactionDTO,
    ReceiptDTO,
)
from apps.realtime.serializers import (
    MessageDeleteSerializer,
    MessageEditSerializer,
    MessageSendSerializer,
    MessageSerializer,
    PinSerializer,
    ReactionSerializer,
    ReceiptSerializer,
    SeenBySerializer,
)
from apps.realtime.services import MessageService, ReactionService, ReceiptService
from core.response import ApiResponse

from .._utils import parse_uuid, service


class MessageAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def ctx(self, request: Request) -> dict:
        return {"request": request}


class MessageListView(MessageAPIView):
    """``GET /chats/<chat_id>/messages/?cursor=<oldest id>&limit=30``

    Newest first. "Load previous messages" passes the oldest loaded id as
    ``cursor``; fewer than ``limit`` results means there is nothing older.
    ``before=false`` loads newer messages instead (catch-up after reconnect).
    """

    def get(self, request: Request, chat_id) -> Response:
        params = request.query_params
        try:
            limit = max(1, min(int(params.get("limit", "30")), 100))
        except (TypeError, ValueError):
            limit = 30
        dto = MessageListQueryDTO(
            chat_id=chat_id,
            cursor=parse_uuid(params.get("cursor")),
            before=str(params.get("before", "true")).lower() not in ("0", "false", "no"),
            limit=limit,
            # ?kind=media: only messages with attachments (the chat's media page)
            kind=params.get("kind") or None,
        )
        messages = service(MessageService, request).list_messages(dto)
        return ApiResponse(data=MessageSerializer(messages, many=True, context=self.ctx(request)).data,
                           message="Messages")


class PinnedMessagesView(MessageAPIView):
    """``GET /chats/<chat_id>/messages/pinned/``"""

    def get(self, request: Request, chat_id) -> Response:
        messages = service(MessageService, request).pinned(chat_id)
        return ApiResponse(data=MessageSerializer(messages, many=True, context=self.ctx(request)).data)


class MessageSendView(MessageAPIView):
    """``POST /chats/<chat_id>/messages/send/``

    JSON ``{content, reply_to?, client_msg_id?}`` or multipart with
    ``files`` repeated for several attachments (and an optional caption in
    ``content``). Retrying with the same ``client_msg_id`` is safe.
    """

    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request: Request, chat_id) -> Response:
        serializer = MessageSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data
        dto = MessageSendDTO(
            content=v.get("content") or "",
            reply_to=v.get("reply_to"),
            client_msg_id=v.get("client_msg_id"),
            files=v.get("files") or [],
            media_ids=v.get("media_ids") or [],
            is_encrypted=v.get("is_encrypted", False),
            encryption=v.get("encryption"),
        )
        message = service(MessageService, request).send_message(chat_id, dto)
        return ApiResponse(data=MessageSerializer(message, context=self.ctx(request)).data,
                           message="Message sent", status_code=status.HTTP_201_CREATED)


class MessageSeenView(MessageAPIView):
    """``POST /chats/<chat_id>/messages/seen/ {message_id?}`` (default: latest).
    Same as the ``chat:seen`` socket event."""

    def post(self, request: Request, chat_id) -> Response:
        serializer = ReceiptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service(ReceiptService, request).mark_seen(
            ReceiptDTO(chat_id=chat_id, message_id=serializer.validated_data.get("message_id"))
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MessageDetailView(MessageAPIView):
    """``PATCH /messages/<id>/ {content}`` edit;
    ``DELETE /messages/<id>/ {for_everyone: bool}`` delete (also ``?for_everyone=true``)."""

    def patch(self, request: Request, message_id) -> Response:
        serializer = MessageEditSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = service(MessageService, request).edit_message(MessageEditDTO(
            message_id=message_id,
            content=serializer.validated_data["content"],
            encryption=serializer.validated_data.get("encryption"),
        ))
        return ApiResponse(data=MessageSerializer(message, context=self.ctx(request)).data, message="Message edited")

    def delete(self, request: Request, message_id) -> Response:
        data = request.data if request.data else {"for_everyone": request.query_params.get("for_everyone", "false")}
        serializer = MessageDeleteSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        result = service(MessageService, request).delete_message(
            MessageDeleteDTO(message_id=message_id, for_everyone=serializer.validated_data["for_everyone"])
        )
        return ApiResponse(data=result, message="Message deleted")


class MessagePinView(MessageAPIView):
    """``POST /messages/<id>/pin/ {pinned: bool}``"""

    def post(self, request: Request, message_id) -> Response:
        serializer = PinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = service(MessageService, request).pin_message(message_id, serializer.validated_data["pinned"])
        return ApiResponse(data=MessageSerializer(message, context=self.ctx(request)).data)


class MessageReactionView(MessageAPIView):
    """``POST /messages/<id>/reactions/ {emoji}`` adds that reaction of mine
    (others of mine stay); ``DELETE ?emoji=`` removes that one, and
    ``DELETE`` with no emoji removes all of mine."""

    def post(self, request: Request, message_id) -> Response:
        serializer = ReactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reactions = service(ReactionService, request).react(
            ReactionDTO(message_id=message_id, emoji=serializer.validated_data.get("emoji"))
        )
        return ApiResponse(data=reactions)

    def delete(self, request: Request, message_id) -> Response:
        emoji = request.query_params.get("emoji") or (request.data or {}).get("emoji")
        reactions = service(ReactionService, request).react(
            ReactionDTO(message_id=message_id, emoji=emoji or None, remove=True)
        )
        return ApiResponse(data=reactions)


class MessageSeenByView(MessageAPIView):
    """``GET /messages/<id>/seen-by/`` -> [{user, seen_at}]"""

    def get(self, request: Request, message_id) -> Response:
        receipts = service(ReceiptService, request).seen_by(message_id)
        return ApiResponse(data=SeenBySerializer(receipts, many=True).data)
