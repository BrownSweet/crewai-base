"""OpenAI-compatible provider boundary: no provider bodies or secrets in application errors."""

from time import perf_counter

from openai import APITimeoutError, AuthenticationError, OpenAI

from crewai_base.core.errors import AppError
from crewai_base.modules.usage.service import record_usage


def complete(snapshot, key, messages, sessions, purpose, run_id=None, response_model=None, max_tokens=4096):
    started, usage, status = perf_counter(), None, "failed"
    usage_id = record_usage(sessions, snapshot, purpose, run_id, 0, "pending")
    try:
        params = {}
        messages = [{"role": item["role"], "content": item["content"]} for item in messages]
        if response_model:
            import json

            messages = [
                {
                    "role": "system",
                    "content": "Return only JSON matching this schema: "
                    + json.dumps(response_model.model_json_schema(), ensure_ascii=False),
                },
                *messages,
            ]
            params["response_format"] = {"type": "json_object"}
        with OpenAI(
            api_key=key, base_url=snapshot["base_url"], timeout=snapshot["timeout_seconds"], max_retries=0
        ) as client:
            response = client.chat.completions.create(
                model=snapshot["model"], messages=messages, max_tokens=max_tokens, **params
            )
        usage = response.usage
        if not response.choices or not response.choices[0].message.content:
            raise AppError("empty_model_response", "模型未返回有效内容")
        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise AppError("model_output_truncated", "模型输出达到长度上限，请缩短输入")
        text = choice.message.content
        if response_model:
            try:
                result = response_model.model_validate_json(text)
            except ValueError:
                raise AppError("invalid_model_output", "模型结果未通过结构校验") from None
        else:
            result = text
        status = "succeeded"
        return result
    except AppError:
        raise
    except APITimeoutError:
        raise AppError("model_timeout", "模型调用超时，请核对配置后手动重试", 504) from None
    except AuthenticationError:
        raise AppError("model_auth_failed", "模型认证失败，请检查 API Key", 502) from None
    except Exception:
        raise AppError("model_call_failed", "模型调用失败，请检查地址、模型名称及服务状态", 502) from None
    finally:
        record_usage(
            sessions,
            snapshot,
            purpose,
            run_id,
            (perf_counter() - started) * 1000,
            status,
            usage,
            usage_id=usage_id,
        )


def make_llm(snapshot, key, sessions, purpose, run_id=None):
    # Lazy import keeps API startup independent of the CrewAI runtime.
    from crewai import BaseLLM
    from crewai.llms.base_llm import llm_call_context, LLMCallType

    class GatewayLLM(BaseLLM):
        def __init__(self):
            super().__init__(model=snapshot["model"], temperature=0.2)

        def call(
            self,
            messages,
            tools=None,
            callbacks=None,
            available_functions=None,
            from_task=None,
            from_agent=None,
            response_model=None,
            **kwargs,
        ):
            if isinstance(messages, str):
                messages = [{"role": "user", "content": messages}]
            with llm_call_context():
                self._emit_call_started_event(
                    messages=messages,
                    tools=tools,
                    callbacks=callbacks,
                    available_functions=available_functions,
                    from_task=from_task,
                    from_agent=from_agent,
                )
                try:
                    result = complete(snapshot, key, messages, sessions, purpose, run_id, response_model)
                    raw = result.model_dump_json() if hasattr(result, "model_dump_json") else result
                    self._emit_call_completed_event(
                        response=raw,
                        call_type=LLMCallType.LLM_CALL,
                        from_task=from_task,
                        from_agent=from_agent,
                    )
                    return result
                except AppError:
                    self._emit_call_failed_event(
                        error="模型调用失败", from_task=from_task, from_agent=from_agent
                    )
                    raise

        def supports_function_calling(self):
            return False

        def supports_stop_words(self):
            return False

    return GatewayLLM()
