
from configs.constants import BOT_name,BOT_QQ

import asyncio
import json
import os
import tempfile
import uuid
from PIL import Image

class BotAPI:
    def __init__(self):
        self.websocket=None

    def bind(self,websocket):
        self.websocket=websocket

    async def _fetch_image_path(self, file_name: str) -> str:
        """从 OneBot 获取图片的本地缓存路径"""
        if not self.websocket:
            return None
        echo_id = str(uuid.uuid4())
        request = {
            "action": "get_image",
            "params": {"file": file_name},
            "echo": echo_id
        }
        await self.websocket.send(json.dumps(request))
        while True:
            resp = json.loads(await self.websocket.recv())
            if resp.get("echo") == echo_id:
                return resp.get("data", {}).get("file")

    def _compress_image_sync(self, input_path: str, max_dimension: int = 1024, quality: int = 85) -> str:
        """同步压缩图片，返回临时文件路径"""
        with Image.open(input_path) as img:
            # 等比例缩放
            ratio = max_dimension / max(img.width, img.height)
            if ratio < 1:
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            # 保存到临时文件
            fd, temp_path = tempfile.mkstemp(suffix='.jpg')
            os.close(fd)
            img.save(temp_path, 'PNG', quality=quality)
            return temp_path

    async def download_image(self, file_name: str, compress: bool = True,
                             max_size_kb: int = 256, max_dimension: int = 1024) -> str:
        """
        获取图片路径，若图片过大则自动压缩
        :param file_name: 图片文件名（来自 OneBot 消息）
        :param compress: 是否启用自动压缩
        :param max_size_kb: 文件大小阈值（KB），超过则压缩
        :param max_dimension: 压缩后图片最大边长（像素）
        :return: 图片本地路径（可能是压缩后的临时文件）
        """
        original_path = await self._fetch_image_path(file_name)
        if not original_path:
            return None

        # 若不需要压缩或文件大小未超限，直接返回原路径
        if not compress:
            return original_path

        try:
            file_size = os.path.getsize(original_path)
            if file_size <= max_size_kb * 1024:
                return original_path
        except OSError:
            return original_path

        # 异步压缩（在线程池执行）
        loop = asyncio.get_running_loop()
        compressed_path = await loop.run_in_executor(
            None, self._compress_image_sync, original_path, max_dimension
        )
        return compressed_path
    
    async def send_group_msg(self,group_id,message):
        if not self.websocket:
            return
        await self.websocket.send(json.dumps({
            "action":"send_group_msg",
            "params":{
                "group_id":int(group_id),
                "message":message
            }
        }))

    async def send_group_forward_msg(self, group_id, messages):
        if not self.websocket:
            return

        fixed_user_id = BOT_QQ
        fixed_nickname = BOT_name

        nodes = []

        for msg in messages:
            node = {
                "type": "node",
                "data": {
                    "user_id": str(fixed_user_id),  # 必须字符串
                    "nickname": fixed_nickname,
                    "content": msg  # 可以是字符串
                }
            }
            nodes.append(node)

        await self.websocket.send(json.dumps({
            "action": "send_group_forward_msg",
            "params": {
                "group_id": int(group_id),
                "messages": nodes
            }
        }))


    async def group_poke(self, group_id,user_id ):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "group_poke",
            "params": {
                "group_id": int(group_id),
                "user_id": int(user_id)
            }
        }))

    async def upload_group_file(self, group_id,file ):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "upload_group_file",
            "params": {
                "group_id": int(group_id),
                "file": file
            }
        }))

    async def send_group_sign(self, group_id):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "send_group_sign",
            "params": {
                "group_id": int(group_id)
            }
        }))

    async def set_group_special_title(self, group_id, user_id, special_title):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "set_group_special_title",
            "params": {
                "group_id": int(group_id),
                "user_id":int(user_id),
                "special_title":special_title,
                "duration": -1
            }
        }))
    
    async def set_msg_emoji_like(self,group_id , message_id, emoji_id=297):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "set_msg_emoji_like",
            "params": {
                "group_id": group_id,
                "message_id": message_id,
                "emoji_id": emoji_id
            }
        }))
    

    async def set_group_whole_ban(self, group_id, enable):
        if not self.websocket:
            return

        await self.websocket.send(json.dumps({
            "action": "set_group_whole_ban",
            "params": {
                "group_id": int(group_id),
                "enable": enable
            }
        }))

    async def get_group_member_list(self,group_id):
        if not self.websocket:
            return

        echo_id = str(uuid.uuid4())

        request = {
            "action": "get_group_member_list",
            "params": {"group_id": int(group_id)},
            "echo": echo_id
        }

        await self.websocket.send(json.dumps(request))

        while True:
            resp = json.loads(await self.websocket.recv())

            if resp.get("echo") == echo_id:
                return resp.get("data", [])

    async def get_message(self,message_id):
        if not self.websocket:
            return
        message_id=int(message_id)
        echo_id = str(uuid.uuid4())

        request = {
            "action": "get_msg",
            "params": {"message_id": int(message_id)},
            "echo": echo_id
        }

        await self.websocket.send(json.dumps(request))

        while True:
            resp = json.loads(await self.websocket.recv())

            if resp.get("echo") == echo_id:
                return resp.get("data", [])

    async def can_send_image(self):
        if not self.websocket:
            return
        echo_id = str(uuid.uuid4())

        request = {
            "action": "can_send_image",
            "echo": echo_id
        }

        await self.websocket.send(json.dumps(request))

        while True:
            resp = json.loads(await self.websocket.recv())

            if resp.get("echo") == echo_id:
                return resp.get("data", []).get("yes")
