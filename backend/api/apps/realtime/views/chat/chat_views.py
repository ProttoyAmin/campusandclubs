"""REST views for chats. Views only: parse input -> DTO, call a service,
serialize the result. Permissions and rules live in services + policies."""
from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.realtime.dtos import (
    ChatActionDTO,
    ChatFlagDTO,
    ChatMuteDTO,
    ChatStartDTO,
    GroupChatCreateDTO,
)
from apps.realtime.repositories import InboxFolder
from apps.realtime.serializers import (
    ChatSerializer,
    ChatStartSerializer,
    FlagSerializer,
    GroupChatCreateSerializer,
    MessageSerializer,
    MuteSerializer,
)
from apps.realtime.services import ChatService

from .._utils import service


class ChatAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def svc(self, request: Request) -> ChatService:
        return service(ChatService, request)

    def chat_response(self, request: Request, chat, code=status.HTTP_200_OK) -> Response:
        return Response(ChatSerializer(chat, context={"request": request}).data, status=code)


class ChatListView(ChatAPIView):
    """``GET /chats/?folder=inbox|requests|archived``"""

    def get(self, request: Request) -> Response:
        folder = request.query_params.get("folder", InboxFolder.INBOX)
        chats = self.svc(request).list_chats(folder)
        return Response(ChatSerializer(chats, many=True, context={"request": request}).data)


class ChatPendingView(ChatAPIView):
    """``GET /chats/requests/`` — message requests waiting for me."""

    def get(self, request: Request) -> Response:
        chats = self.svc(request).list_chats(InboxFolder.REQUESTS)
        return Response(ChatSerializer(chats, many=True, context={"request": request}).data)


class ChatUnreadView(ChatAPIView):
    """``GET /chats/unread/`` -> {chats, messages, requests} for the sidebar badge."""

    def get(self, request: Request) -> Response:
        return Response(self.svc(request).unread_totals())


class ChatDetailView(ChatAPIView):
    """``GET /chats/<id>/``; ``PATCH {name}`` renames it for everyone;
    ``DELETE`` deletes it for me, ``DELETE ?everyone=true`` deletes a group
    for every member (group admins)."""

    def get(self, request: Request, chat_id) -> Response:
        return self.chat_response(request, self.svc(request).get_chat(chat_id))

    def patch(self, request: Request, chat_id) -> Response:
        name = request.data.get("name")
        if name is not None and not isinstance(name, str):
            return Response({"detail": "name must be text."}, status=status.HTTP_400_BAD_REQUEST)
        return self.chat_response(request, self.svc(request).rename(chat_id, name))

    def delete(self, request: Request, chat_id) -> Response:
        if str(request.query_params.get("everyone", "")).lower() in ("1", "true", "yes"):
            self.svc(request).delete_for_everyone(chat_id)
        else:
            self.svc(request).delete_for_me(chat_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatClearView(ChatAPIView):
    """``POST /chats/<id>/clear/``: clear the history for me (the chat stays)."""

    def post(self, request: Request, chat_id) -> Response:
        return self.chat_response(request, self.svc(request).clear_history(chat_id))


class ChatStartView(ChatAPIView):
    """``POST /chats/start/`` — get-or-create a chat AND send the first message."""

    def post(self, request: Request) -> Response:
        serializer = ChatStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        chat, created, message = self.svc(request).start_chat(ChatStartDTO(
            participant_ids=list(data["participant_ids"]),
            content=data["content"],
            name=data.get("name") or None,
        ))
        ctx = {"request": request}
        return Response(
            {
                "chat": ChatSerializer(chat, context=ctx).data,
                "message": MessageSerializer(message, context=ctx).data,
                "created": created,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class GroupChatCreateView(ChatAPIView):
    """``POST /chats/group/``"""

    def post(self, request: Request) -> Response:
        serializer = GroupChatCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chat = self.svc(request).create_group(GroupChatCreateDTO(
            name=serializer.validated_data["name"],
            participant_ids=list(serializer.validated_data["participant_ids"]),
        ))
        return self.chat_response(request, chat, status.HTTP_201_CREATED)


class ChatAcceptView(ChatAPIView):
    def post(self, request: Request, chat_id) -> Response:
        return self.chat_response(request, self.svc(request).accept_chat(ChatActionDTO(chat_id=chat_id)))


class ChatDeclineView(ChatAPIView):
    def post(self, request: Request, chat_id) -> Response:
        self.svc(request).decline_chat(ChatActionDTO(chat_id=chat_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatLeaveView(ChatAPIView):
    def post(self, request: Request, chat_id) -> Response:
        self.svc(request).leave_chat(chat_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatBlockView(ChatAPIView):
    def post(self, request: Request, chat_id) -> Response:
        self.svc(request).block_chat(chat_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChatPinView(ChatAPIView):
    """``POST /chats/<id>/pin/ {value: bool}``"""

    def post(self, request: Request, chat_id) -> Response:
        s = FlagSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self.chat_response(request, self.svc(request).pin_chat(ChatFlagDTO(chat_id, s.validated_data["value"])))


class ChatArchiveView(ChatAPIView):
    """``POST /chats/<id>/archive/ {value: bool}``"""

    def post(self, request: Request, chat_id) -> Response:
        s = FlagSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self.chat_response(request, self.svc(request).archive_chat(ChatFlagDTO(chat_id, s.validated_data["value"])))


class ChatUnreadMarkView(ChatAPIView):
    """``POST /chats/<id>/unread/ {value: bool}`` — true: mark unread, false: mark read."""

    def post(self, request: Request, chat_id) -> Response:
        s = FlagSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self.chat_response(request, self.svc(request).mark_unread(ChatFlagDTO(chat_id, s.validated_data["value"])))


class ChatMuteView(ChatAPIView):
    """``POST /chats/<id>/mute/ {hours: 8}`` or ``{hours: null}`` (until turned
    back on); ``DELETE`` unmutes."""

    def post(self, request: Request, chat_id) -> Response:
        s = MuteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        dto = ChatMuteDTO(chat_id=chat_id, muted=s.validated_data["muted"], hours=s.validated_data["hours"])
        return self.chat_response(request, self.svc(request).mute_chat(dto))

    def delete(self, request: Request, chat_id) -> Response:
        return self.chat_response(request, self.svc(request).mute_chat(ChatMuteDTO(chat_id=chat_id, muted=False)))
