"""L1 catalog：题库加载与覆盖矩阵（波次 E suites）。"""



from eval.catalog import (

    TASKS_PATH,

    contract_task_ids_in_matrix,

    filled_arch_slots,

    filled_slots,

    l4_task_ids_in_matrix,

    load_live_arch_tasks,

    load_live_cap_tasks,

    load_live_tasks,

    load_pipeline_tasks,

    load_tasks,

    open_arch_slots,

    open_slots,

    resolve_task_suites,

    suite_summary,

    tasks_with_tag,

)

from eval.catalog.coverage.contract import slots_for_task

from eval.catalog.coverage.l4_arch import slots_for_arch_task





def test_unified_tasks_file_exists():

    assert TASKS_PATH.is_file()





def test_unified_task_count():

    assert len(load_tasks()) == 32





def test_suite_summary_counts():

    summary = suite_summary()

    assert summary["contract"] == 20

    assert summary["live-cap"] == 12

    assert summary["live-arch"] >= 2





def test_contract_task_count():

    assert len(load_pipeline_tasks()) == 20





def test_live_cap_task_count():

    assert len(load_live_cap_tasks()) == 12





def test_live_arch_task_count():

    ids = {t["id"] for t in load_live_arch_tasks()}

    assert ids >= {"nameerror_calc", "import_chain_rate"}





def test_live_all_is_arch_plus_cap():

    live_ids = {t["id"] for t in load_live_tasks()}

    arch_ids = {t["id"] for t in load_live_arch_tasks()}

    cap_ids = {t["id"] for t in load_live_cap_tasks()}

    assert live_ids == arch_ids | cap_ids





def test_all_tasks_have_suites_or_legacy_tags():

    for task in load_tasks():

        assert resolve_task_suites(task), f"{task['id']} 无 suites"





def test_contract_matrix_maps_to_existing_tasks():

    pipeline_ids = {t["id"] for t in load_pipeline_tasks()}

    matrix_ids = contract_task_ids_in_matrix()

    assert matrix_ids <= pipeline_ids





def test_l4_difficulty_matrix_covers_live_cap_tasks():

    cap_ids = {t["id"] for t in load_live_cap_tasks()}

    # live-arch 题可能不在 difficulty 矩阵（架构题单独矩阵）

    assert l4_task_ids_in_matrix() == cap_ids





def test_contract_open_slots_are_framework_placeholders():

    assert len(open_slots()) == 0





def test_l4_arch_open_slots_exist_for_expansion():

    assert len(open_arch_slots()) >= 10





def test_arch_matrix_filled_tasks_exist_in_catalog():

    for slot in filled_arch_slots():

        assert slot.task_id

        load_tasks()  # validates json

        task = next(t for t in load_tasks() if t["id"] == slot.task_id)

        assert task.get("architecture") or "live-arch" in resolve_task_suites(task)





def test_every_pipeline_task_has_at_least_one_matrix_slot():

    for task in load_pipeline_tasks():

        assert slots_for_task(task["id"]), f"{task['id']} 未登记在 CONTRACT_COVERAGE"





def test_arch_registered_tasks_have_slots():

    for task in load_live_arch_tasks():

        if task["id"] in {s.task_id for s in filled_arch_slots()}:

            assert slots_for_arch_task(task["id"])





def test_no_legacy_task_json_duplicates():

    tasks_dir = TASKS_PATH.parent

    assert not (tasks_dir / "l4" / "tasks.json").is_file()

    assert not (tasks_dir / "contract" / "tasks.json").is_file()





def test_fake_script_iff_contract_suite():

    for task in load_tasks():

        tid = task["id"]

        suites = resolve_task_suites(task)

        has_contract = "contract" in suites

        has_fake = bool(task.get("fake_script"))

        assert has_fake == has_contract, f"{tid}: fake_script 与 contract suite 须一致"

