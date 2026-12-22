from loop_ai.runtime import TaskCancelled, TaskQueue


def test_queue_survives_restart_and_claims_tasks(tmp_path):
    path = tmp_path / "queue.sqlite3"
    first = TaskQueue(path)
    task_id = first.enqueue("browser", {"url": "https://example.com"})
    second = TaskQueue(path)
    task = second.claim()
    assert task["id"] == task_id
    assert task["payload"]["url"] == "https://example.com"
    second.finish(task_id, {"ok": True})
    assert second.get(task_id)["status"] == "completed"


def test_cancel_signals_running_task(tmp_path):
    queue = TaskQueue(tmp_path / "queue.sqlite3")
    task_id = queue.enqueue("browser", {})
    queue.claim()
    assert queue.cancel(task_id)
    try:
        queue.cancellation_point(task_id)
    except TaskCancelled:
        pass
    else:
        raise AssertionError("cancellation point did not raise")


def test_recovery_requeues_expired_running_tasks(tmp_path):
    queue = TaskQueue(tmp_path / "queue.sqlite3", lease_seconds=10)
    task_id = queue.enqueue("test", {})
    queue.claim()
    with queue._connect() as db:
        db.execute("UPDATE tasks SET lease_until=0 WHERE id=?", (task_id,))
    assert queue.recover() == 1
    assert queue.get(task_id)["status"] == "queued"


def test_cancelled_running_task_has_cancelled_terminal_state(tmp_path):
    queue = TaskQueue(tmp_path / "queue.sqlite3")
    task_id = queue.enqueue("browser", {})
    queue.claim(task_id)
    assert queue.cancel(task_id)
    queue.fail(task_id, "cancelled by user")
    assert queue.get(task_id)["status"] == "cancelled"
