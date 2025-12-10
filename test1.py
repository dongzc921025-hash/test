import requests
import json

# 配置基础信息
BASE_URL = "https://aihub-test.voyahgpt.voyah.cn"
APP_ID = "20009"  # 原始请求ID，注意接口返回的 data.id 是 20035，发布时通常使用返回的ID
HEADERS = {
    "Authorization": "Bearer 0e8dd87ffc014586b1d87e809993240b",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0"  # 建议加上 User-Agent 防拦截
}


def get_app_info(app_id):
    """获取应用基本信息"""
    url = f"{BASE_URL}/tenant-api/tai/aiapp/get"
    params = {"id": app_id}

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        res_json = response.json()
        if res_json.get("code") == 0:
            return res_json["data"]
        else:
            print(f"获取应用信息失败: {res_json.get('msg')}")
            return None
    except Exception as e:
        print(f"请求应用信息异常: {e}")
        return None


def get_app_config(app_id):
    """获取应用配置信息"""
    url = f"{BASE_URL}/tenant-api/tai/aiapp/find-ai-config"
    params = {"id": app_id}

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        res_json = response.json()
        if res_json.get("code") == 0:
            return res_json["data"]
        else:
            print(f"获取配置信息失败: {res_json.get('msg')}")
            return None
    except Exception as e:
        print(f"请求配置信息异常: {e}")
        return None


def transform_workflow_tools(tools):
    """处理工作流工具数据转换"""
    if not tools:
        return []

    result = []
    for tool in tools:
        # 深拷贝以防修改原数据
        t = tool.copy()
        # 目标格式中 toolName 需要加上 workflow_ 前缀
        if not t.get("toolName", "").startswith("workflow_"):
            t["toolName"] = f"workflow_{t.get('toolName')}"

        # 确保 workflowDescription 字段存在
        if "workflowDescription" not in t or t["workflowDescription"] is None:
            t["workflowDescription"] = t.get("description", "") or "test"  # 示例中默认为test或空

        result.append(t)
    return result


def transform_agent_tools(tools):
    """处理普通工具数据转换"""
    if not tools:
        return []
    result = []
    for tool in tools:
        t = tool.copy()
        # 添加 isWebSearch 字段
        t["isWebSearch"] = False
        # 映射 toolName -> tool_name
        t["tool_name"] = t.get("toolName")
        result.append(t)
    return result


def deploy_app(info_data, config_data):
    """封装数据并调用发布接口"""
    deploy_url = f"{BASE_URL}/tenant-api/tai/aiapp/deploy"

    # 1. 构建 trainEnv
    # 注意：示例中 namespace 为 "default"，source 中 clusterName 为 null，这里做默认处理
    cluster_id = info_data.get("clusterId")
    train_env = {
        "envId": cluster_id,
        "id": cluster_id,
        "namespace": info_data.get("clusterName") if info_data.get("clusterName") else "default"
    }

    # 2. 构建 configInfo
    # 需要将驼峰命名(camelCase)转为下划线命名(snake_case)或根据目标接口特定要求转换

    # 提取 ID 列表
    dataset_ids = [item["id"] for item in config_data.get("datasets", [])] if config_data.get("datasets") else []
    cabin_ids = [item["id"] for item in config_data.get("cabins", [])] if config_data.get("cabins") else []
    mcp_ids = [item["id"] for item in config_data.get("mcpTools", [])] if config_data.get("mcpTools") else []

    # 精简 instructions
    instructions = []
    if config_data.get("instructions"):
        for ins in config_data["instructions"]:
            instructions.append({
                "name": ins.get("name"),
                "description": ins.get("description")
            })

    # 处理敏感词配置 key 转换
    sensitive_config = config_data.get("sensitiveWordAvoidance", {})
    if sensitive_config:
        # 确保 key 名称符合 deploy 接口要求 (find接口返回 snake_case, deploy 也是 snake_case，直接用)
        pass

    config_info = {
        "rag_function": config_data.get("ragFunction"),
        "topK": config_data.get("topK"),
        "scoreThreshold": config_data.get("scoreThreshold"),
        "rerankModel": config_data.get("rerankModel"),
        "custom_upload_enabled": config_data.get("customUploadEnabled"),
        "multiChatEnabled": config_data.get("multiChatEnabled"),
        "userMultiChatEnabled": config_data.get("userMultiChatEnabled"),
        "voiceChatEnabled": config_data.get("voiceChatEnabled"),
        "files_config": {},  # 示例为空
        "pre_prompt": config_data.get("prePrompt"),

        "opening_statement": {
            "enabled": config_data.get("openingStatement", {}).get("enabled"),
            "data": config_data.get("openingStatement", {}).get("data")
        },

        "suggested_questions_after_answer": config_data.get("suggestedQuestions"),  # 注意 key 变化
        "defaultQuestions": config_data.get("defaultQuestions"),

        "datasetIds": dataset_ids,
        "cabinIds": cabin_ids,
        "cabinsModel": config_data.get("cabinsModel"),

        # 变量配置映射为 user_input_form
        "user_input_form": config_data.get("variables"),

        "instructions": instructions,
        "sensitive_word_avoidance": sensitive_config,

        # 将 TabDisplayInfo key 保持不变，但 json key 名需为 snake_case (tab_display_info)
        "tab_display_info": config_data.get("tabDisplayInfo"),

        "tools": transform_agent_tools(config_data.get("agentTools")),
        "workflowTools": transform_workflow_tools(config_data.get("workflowTools")),

        "memory_config": config_data.get("memory_config"),
        "mcpIds": mcp_ids,
        "variables_metadata": config_data.get("variables_metadata"),

        "kbRecallMode": config_data.get("kbRecallMode"),
        "enable_websearch": config_data.get("enable_websearch"),
        "modelId": config_data.get("modelId"),

        # 模型参数转换 camel -> snake
        "presence_penalty": config_data.get("presencePenalty"),
        "max_tokens": config_data.get("maxToken"),
        "top_p": config_data.get("topP"),
        "frequency_penalty": config_data.get("frequencyPenalty"),
        "temperature": config_data.get("temperature"),
    }

    # 3. 组装最终 Payload
    payload = {
        "configInfo": config_info,
        "id": str(info_data.get("id")),  # 注意这里用的是 info 接口返回的内部 ID (20035)
        "trainEnv": train_env
    }

    # print(json.dumps(payload, ensure_ascii=False, indent=2)) # 调试用：打印请求体

    try:
        response = requests.post(deploy_url, headers=HEADERS, json=payload)
        # response.raise_for_status() # 根据情况是否抛出异常
        print(f"Status Code: {response.status_code}")
        print("Response:", response.text)

        res_json = response.json()
        if res_json.get("code") == 0:
            print(">>> 应用发布成功！")
        else:
            print(f">>> 应用发布失败: {res_json.get('msg')}")

    except Exception as e:
        print(f"发布请求异常: {e}")


def cancel_deploy(app_id):
    """
    停止发布应用
    接口: /tenant-api/tai/aiapp/cancel-deploy
    参数: id (Query Parameter)
    Method: POST
    """
    url = f"{BASE_URL}/tenant-api/tai/aiapp/cancel-deploy"
    # 这里使用的是外部传入的 ID (20027)，作为 Query Parameter 传递
    params = {"id": app_id}

    try:
        print(f"正在停 #添加测试代码1止发布应用 (App ID: {app_id})...")
        # 虽然是 POST 请求，但参数是在 URL 中的，所以用 params
        response = requests.post(url, headers=HEADERS, params=params)




        print(f"停止发布响应状态码: {response.status_code}")

        res_json = response.json()
        if res_json.get("code") == 0 and res_json.get("data") is True:
            print(">>> 应用停止发布成功！")
            return True
        else:
            print(f">>> 应用停止发布失败: {res_json.get('msg')}")
            print(f"完整响应: {response.text}")
            return False

    except Exception as e:
        print(f"停 #添加测试代码1止发布请求异常: {e}")
        return False

def main():
    # 1. 获取基本信息
    print("正在获取应用基本信息...")
    info_data = get_app_info(APP_ID)
    if not info_data:
        return

    # 2. 获取配置信息
    print("正在获取应用配置信息...")
    config_data = get_app_config(APP_ID)
    if not config_data:
        return

    # 3. 转换并发布
    print("正在发布应用...")
    deploy_app(info_data, config_data)

    # 4. 执行停止发布操作
    # 添加测试代码1
    #cancel_deploy(APP_ID)


if __name__ == "__main__":
    cancel_deploy(APP_ID)
    #添加测试代码1
    main()