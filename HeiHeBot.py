import time
from algorithm_py import algorithm_py
import aiohttp
from typing import Optional, Any
import asyncio
from writelog import HandleLog
import signal
import model
import commands
import time
from deepseek import deepseek
import json
import traceback
from config import CONFIG

logger = HandleLog(__name__)
algor = algorithm_py()
ch = commands.CommandHandler()
dp = deepseek()

class HeiheBot:
    def __init__(self, base_params: dict, timeout:int = 30, retries: int = 3, interval: float = 15.0):
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.retries = retries
        self.base_url = "https://api.xiaoheihe.cn"
        self.interval = interval
        self._session: Optional[aiohttp.ClientSession] = None
        self._running = False
        self.params = base_params

    async def __aenter__(self):
        headers = {
            "user-agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
            "cookie": CONFIG.cookie,
            "Referer": "https://www.xiaoheihe.cn/",
        }
        self._session = aiohttp.ClientSession(
            timeout=self.timeout,
            headers=headers,
            raise_for_status=True,
        )
        logger.info("初始化完成，轮询启动")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # 保存命令配置
        with open ("command_temp.json", "w", encoding="UTF-8")as f:
            f.write(ch.config.model_dump_json())
        
        if self._session:
            await self._session.close()
        await ch._close_db()

    async def _request(self, method: str, path: str, **kwargs) -> Any:
        """统一请求入口，带自动重试和错误处理"""
        url = f"{self.base_url}{path}" if self.base_url else path
        for attempt in range(1, self.retries + 1):
            try:
                if self._session is None: 
                    logger.critical("错误!!!")
                    return
                async with self._session.request(method, url, **kwargs) as resp:
                    # 根据 content-type 自动解析 JSON 或文本
                    if "application/json" in resp.content_type:
                        return await resp.json()
                    return await resp.text()
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                if attempt == self.retries: raise
                logger.warning(f"请求失败 (尝试 {attempt}/{self.retries}): {e}，1秒后重试...")
                await asyncio.sleep(1)

    def get_params(self):
        params = self.params
        t = time.time()
        r = algor.vv('/bbs/app/comment/create', int(t))
        params.update(r)
        return params
    
    async def edit_passage(self, title, text, link_id, link_tag: int=27,cover: Optional[list] = None, wordcount: Optional[int]=None, hashtags: Optional[list[str]]=None):
        data = {"text": json.dumps([{"text": text,"type":"text"}, cover]) if cover is not None else json.dumps([{"text": text,"type":"html"}]), 
                "title": title,
                "desc": "", "post_type": 1,"view_limit": 1,"link_tag": link_tag,
                "post_card_ids":"","topic_ids": 7214,"original": 1,"declaration": 1,
                "extra_declaration": 0,"edit": 1,"link_id": link_id}
        if wordcount is not None: data["words_count"] = wordcount
        if hashtags is not None: data["hashtags"] = hashtags
        
        logger.debug(data)
        r = await self._request("POST", "/bbs/app/api/link/post", params=self.get_params(), data=data)

        r = model.EditResult(**r)
        if r.status == "failed":
            logger.error(f"发生错误{r.msg}")
        logger.info(f"{r.status} {r.msg}, linkid: {r.result.link_id}")
    
    async def start(self):
        """启动轮询（阻塞当前线程，直到 stop() 被调用或收到 SIGINT/SIGTERM）"""
        self._running = True
        path = "/bbs/app/user/message"


        # 注册信号处理，使得Ctrl+C停止
        def _stop_signal(signum, frame):
            logger.info(f"收到信号 {signum}，停止...")
            self.stop()

        original_sigint = signal.signal(signal.SIGINT, _stop_signal)
        original_sigterm = signal.signal(signal.SIGTERM, _stop_signal)

        try:
            while self._running:
                params = self.get_params()
                params["list_type"] = 0
                params["offset"] = 0
                params["limit"] = 20
                params["no_more"] = "false"
                start_time = time.monotonic()
                data = await self._request("GET", path, params=params)
                await self.handle(data)

                # 精确等待，补偿请求消耗的时间
                elapsed = time.monotonic() - start_time
                wait_time = self.interval - elapsed
                while wait_time > 0 and self._running:
                    await asyncio.sleep(min(0.5, wait_time))
                    wait_time = self.interval - (time.monotonic() - start_time)
        finally:
            # 恢复原始信号处理
            signal.signal(signal.SIGINT, original_sigint)
            signal.signal(signal.SIGTERM, original_sigterm)
            logger.info("轮询已停止")

    def stop(self):
        """停止轮询"""
        self._running = False

    async def handle(self, data: dict):
        res = model.ApiResponse(**data)
        if res.result.message_unread_num is None or res.result.messages is None:
            
            logger.error(f"message_unread为None,响应:{res}")
            return
        unread = res.result.message_unread_num.comment
        if unread == 0: return
        for message in res.result.messages[:unread]:
            try:
                msg = message.comment_a_text.split()[0].strip()
                username = message.user_a.username
                uid = message.user_a.userid
                linkid = message.linkid
            
                logger.info(f"在“{message.link_title}”收到“{username}”({uid})的消息: {msg}")
                res = str(linkid) in commands._passages
                if not msg.startswith("/") and res:
                    # 有处理本帖子的特定函数并且不是命令
                    res:Any = await ch.dispatch_command_passage(str(linkid), message)
                    logger.info(f"命令响应函数执行结果:{await res[1](self)}")
                    await self.reply(res[0], linkid, message.comment_a_id, message.root_comment_id)
                    return
            
                # 如果是命令处理命令
                ans = await ch.dispatch_command(msg[1:], message)
            
                if ans is None: ans = dp.getDeepAns([{"role": "user", "content": msg}]) # 最终使用deepseek   
            
                await self.reply(ans, linkid, message.comment_a_id, message.root_comment_id)
    
            except Exception as e:
                logger.error(f"处理消息时发生错误{e}")
            finally:
                continue

    async def reply(self, message: str, link_id: int, reply_id: int=-1, root_id: int=-1):
        data = {
            "is_cy": "0",
            "link_id": link_id,
            "reply_id": reply_id,
            "root_id": root_id,
            "text": f"{message}(t:{str(int(time.time()))[-4:]})", # 防止发生“多次发送相同内容”拦截
        }
        r = await self._request("POST", "/bbs/app/comment/create", params=self.get_params(), data=data)
        logger.debug(r)
        r = model.ReplyResult(**r)
        if not r.commentid: logger.error(f"回复失败!{r.msg}")
        logger.info(f"{r.status}回复{message}给link_id: {link_id}, reply_id: {reply_id},root_id:{root_id},响应后comment_id:{r.commentid}.{r.msg}")



async def main():
    async with HeiheBot(base_params=CONFIG.base_param) as client:
        await client.start()

if __name__ == "__main__":
    logger.debug("调试模式已启动，控制台可能会出现较多信息")
    retries = 0
    while retries < 20:
        try:
            asyncio.run(main())
            break
        except Exception as e:
            logger.critical(f"严重错误,发生{e}错误，等待 10s 后重新启动进程,{retries}")
            time.sleep(10)
            retries+=1
            traceback.print_exc() 
