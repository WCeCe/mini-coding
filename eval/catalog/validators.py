"""统一任务 schema 校验（波次 E：suites 体系，兼容 legacy tags）。"""



from __future__ import annotations



from eval.catalog.schema import validate_task

from eval.catalog.suites import VALID_SUITES, resolve_task_suites





def validate_task_entry(task: dict) -> list[str]:

    """任意任务：基础 schema + suite 规则。"""

    errors = validate_task(task)

    task_id = task.get("id", "<unknown>")



    suites = resolve_task_suites(task)

    if not suites:

        errors.append(

            f"任务 {task_id} 须含 suites 或 legacy tags（pipeline→contract, live→live-cap）",

        )

        return errors



    explicit = task.get("suites")

    if explicit is not None:

        if not isinstance(explicit, list):

            errors.append("suites 须为数组")

        else:

            for s in explicit:

                if s not in VALID_SUITES:

                    errors.append(f"无效 suite {s!r}；可选 {sorted(VALID_SUITES)}")



    if "live-cap" in suites and "live-arch" in suites:

        errors.append(f"任务 {task_id} 的 live-cap 与 live-arch 互斥（请拆题或只选其一）")



    has_fake = bool(task.get("fake_script"))

    has_arch = bool(task.get("architecture"))



    if "contract" in suites:

        if not has_fake:

            errors.append(f"contract 任务 {task_id} 须含 fake_script")

        if not has_arch:

            errors.append(f"contract 任务 {task_id} 须含 architecture")



    if "live-arch" in suites:

        if not has_arch:

            errors.append(f"live-arch 任务 {task_id} 须含 architecture")

        if has_fake and "contract" not in suites:

            errors.append(

                f"纯 live-arch 任务 {task_id} 不得含 fake_script（双 suite 除外）",

            )



    if "comparative" in suites and "live-arch" not in suites and "live-cap" not in suites:

        errors.append(f"comparative 任务 {task_id} 须同时含 live-arch 或 live-cap")



    if has_fake and not has_arch:

        errors.append(f"含 fake_script 的任务 {task_id} 须含 architecture")



    # legacy tags：仅警告性一致（不阻断迁移期）

    tags = task.get("tags")

    if tags is not None and not isinstance(tags, list):

        errors.append("tags 须为数组")



    return errors





def validate_l4_task(task: dict) -> list[str]:

    """向后兼容：live 套件题。"""

    return validate_task_entry(task)





def validate_contract_task(task: dict) -> list[str]:

    """向后兼容：contract 套件题。"""

    errors = validate_task_entry(task)

    task_id = task.get("id", "<unknown>")

    if "contract" not in resolve_task_suites(task):

        errors.append(f"contract 校验：任务 {task_id} 不在 contract suite")

    return errors


