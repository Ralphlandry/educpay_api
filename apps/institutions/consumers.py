from channels.generic.websocket import AsyncWebsocketConsumer
import json


# class NotificationConsumer(AsyncWebsocketConsumer):
#     async def connect(self):
#         self.group_name = "notifications"
#         await self.channel_layer.group_add(
#             self.group_name,
#             self.channel_name
#         )
#         await self.accept()

#     async def disconnect(self, close_code):
#         await self.channel_layer.group_discard(
#             self.group_name,
#             self.channel_name
#         )

#     async def send_notification(self, event):
#         await self.send(text_data=json.dumps(event["content"]))


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        institution_id = self.scope['url_route']['kwargs']['institution_id']
        self.group_name = f"notifications_{institution_id}"
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def send_notification(self, event):
        await self.send(text_data=json.dumps(event["content"]))