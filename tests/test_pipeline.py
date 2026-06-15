import pytest
from unittest.mock import patch, MagicMock

# Identity decorator mock to keep original functions intact
def identity_decorator(*args, **kwargs):
    if len(args) == 1 and callable(args[0]):
        return args[0]
    return lambda f: f

# Patch Prefect task/flow decorators before importing
with patch("prefect.flow", identity_decorator), \
     patch("prefect.task", identity_decorator):
    from src.pipeline.orchestrator import run_ingestion, run_dbt, run_training

def test_run_ingestion():
    with patch("src.pipeline.ingest.ingest_raw_data") as mock_ingest:
        run_ingestion()
        mock_ingest.assert_called_once()

def test_run_training():
    with patch("src.pipeline.train.train_all_models") as mock_train:
        run_training()
        mock_train.assert_called_once()

@patch("subprocess.run")
def test_run_dbt_success(mock_sub_run):
    mock_res = MagicMock()
    mock_res.returncode = 0
    mock_res.stdout = "dbt successfully built views"
    mock_sub_run.return_value = mock_res
    
    run_dbt()
    assert mock_sub_run.call_count == 2
    args_list = [call[0][0] for call in mock_sub_run.call_args_list]
    assert any("run" in cmd for cmd in args_list)
    assert any("test" in cmd for cmd in args_list)

@patch("subprocess.run")
def test_run_dbt_failure(mock_sub_run):
    mock_res = MagicMock()
    mock_res.returncode = 1
    mock_res.stdout = "error output"
    mock_res.stderr = "dbt compile compilation error"
    mock_sub_run.return_value = mock_res
    
    with pytest.raises(RuntimeError):
        run_dbt()
