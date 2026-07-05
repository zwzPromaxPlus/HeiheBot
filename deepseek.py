import json
from openai import OpenAI
from writelog import HandleLog
import datetime
from config import CONFIG

logger = HandleLog(__name__)

class deepseek:
    def __init__(self):
        self.client = OpenAI(api_key=CONFIG.deepseek.api_key, base_url="https://api.deepseek.com") # 初始化deepseek的api

    def getDeepAns(self, messages: list, model: str="deepseek-v4-flash", init=True) -> str:
        """普通版获取deepseek的回复

        Args:
            message (str): 用户消息
        """
        if init: messages.insert(0,{"role": "system", "content": CONFIG.deepseek.base_prompt})
        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=1024,
            temperature=0.7
        )
        content = response.choices[0].message.content
        if content is None : return ""
        # logger.debug(content)
        return content.strip()
    
    def note(self, message) -> str:
        logger.warning(f"需要被注意的事情{message}")
        with open ("notes.txt", "a+") as f:
            f.write(f"{datetime.datetime.now()} [note]: {message}")
        return "Successfully"

    def deepAnsWithFunc(self, messages: list, tools: list, model: str="deepseek-v4-flash") -> list:
        """使用function calling的deepseek

        Args:
            messages (list): messages聊天记录
            tools (list): 工具列表
            tempera (float, optional): 温度. Defaults to 0.3.
            deepthinking (bool): 是否启用深度思考. Defaults to false
        Returns:
            list: 0为str,模型响应文本, 1为bool是否调用函数
        """
        messages[0]["content"] += "你每次最多运行一个函数!"

        response = self.client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.6
        )
        tool_calls = response.choices[0].message.tool_calls
        if tool_calls:
            tool_call = tool_calls[0]
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            function_response = None
            # 根据函数名调用模拟函数
            match function_name:
                case "access":
                    function_response = "成功"
            logger.info(f"{function_name}运行结果: {function_response}")
            # 将结果返回给模型（但不执行实际功能）
            messages.append(response.choices[0].message)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(function_response)
            })
            second_response = self.client.chat.completions.create(
                model=model,
                messages=messages
            )
                
            return [str(second_response.choices[0].message.content).strip(), True]
        else:
            return [str(response.choices[0].message.content).strip(), False]
