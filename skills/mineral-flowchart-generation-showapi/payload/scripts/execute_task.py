#!/usr/bin/env python3
"""
选矿流程设计 - 执行任务接口（真实调用时使用）
基于选矿实验报告全文及可选化验数据，异步提交数质量流程图生成任务。

调用方式:
  python scripts/execute_task.py --report-text "选矿实验报告全文"
  python scripts/execute_task.py --report-file ./选矿试验报告.md
  python scripts/execute_task.py --report-file ./选矿试验报告.md --assay-data '{"原矿":{"Cu":"0.68%"}}'

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    report_text: str,
    assay_data: str = ""
) -> dict:
    """
    提交选矿数质量流程图生成异步任务

    Args:
        report_text: 选矿实验报告全文（必填），包含各作业点的原始产率、品位等测量数据
        assay_data: 选矿厂化验数据（选填），JSON字符串格式，可补充更精确的化验品位数据

    Returns:
        dict: 异步任务提交响应，包含 showapi_res_body（含 task_id）、showapi_res_code 等字段
    """
    # 0. 入参校验与清洗
    report_text = (report_text or "").strip()
    if not report_text:
        raise ValueError("report_text 不能为空：请提供选矿实验报告全文（含各作业点产率、品位等测量数据）。")

    assay_data = (assay_data or "").strip()
    if assay_data:
        # 化验数据应为 JSON 字符串，提交前校验并规范化，避免无效调用产生扣费
        try:
            assay_data = json.dumps(json.loads(assay_data), ensure_ascii=False)
        except json.JSONDecodeError as e:
            raise ValueError(f"assay_data 必须为合法的 JSON 字符串: {e}")

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求
    url = "https://route.showapi.com/flow/execute/6a66fb053c51f2e6590227df"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体
    payload = {
        "report_text": report_text
    }

    # 可选参数
    if assay_data:
        payload["assay_data"] = assay_data

    # 3. 构建查询参数（包含 appKey；本技能含生图与内部轮询，耗时较长，强制异步模式）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": "async"})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="选矿流程设计 - 异步提交数质量流程图生成任务")
    parser.add_argument("--report-text", "-r", default="", help="选矿实验报告全文（与 --report-file 二选一）")
    parser.add_argument("--report-file", "-f", default="", help="实验报告文件路径（UTF-8编码，适合长文本），与 --report-text 二选一")
    parser.add_argument("--assay-data", "-d", default="", help="选矿厂化验数据（选填，JSON字符串格式）")

    args = parser.parse_args()

    # 报告文本优先取命令行参数，为空时尝试从文件读取
    report_text = args.report_text
    if not report_text.strip() and args.report_file:
        try:
            with open(args.report_file, "r", encoding="utf-8") as f:
                report_text = f.read()
        except OSError as e:
            raise Exception(f"读取报告文件失败: {e}")

    if not report_text.strip():
        parser.error("必须提供选矿实验报告全文：请使用 --report-text 或 --report-file 传入。")

    result = execute_task(
        report_text=report_text,
        assay_data=args.assay_data
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()