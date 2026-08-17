import json
from channels.generic.websocket import AsyncWebsocketConsumer

class DashboardConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("dashboard_group", self.channel_name)
        await self.accept()
        print("🟢 WebSocket Connected to Dashboard!")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("dashboard_group", self.channel_name)
        print("🔴 WebSocket Disconnected!")

    # 🟢 ഡാഷ്‌ബോർഡിലേക്ക് തത്സമയ അപ്‌ഡേറ്റുകൾ പുഷ് ചെയ്യാനുള്ള ഫങ്ഷൻ
    async def send_order_update(self, event):
        await self.send(text_data=json.dumps(event["data"]))