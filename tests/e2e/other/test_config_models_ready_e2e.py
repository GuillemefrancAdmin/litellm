"""Live e2e: every model group the gateway config declares is loaded and can serve.

The expected names come from the config file the proxy booted with, never from the
proxy itself, so a deployment that failed to load at startup is reported missing
instead of silently dropping out of the check. `E2E_GATEWAY_CONFIG` points at that
file and defaults to the stage-mirror config the suites are written against.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

import pytest
import yaml
from e2e_config import MASTER_KEY
from e2e_http import unwrap
from e2e_metadata import Domain, Route, Subject, meta
from other_client import OtherClient
from pydantic import BaseModel

pytestmark = pytest.mark.e2e


class ConfiguredModel(BaseModel, frozen=True):
    model_name: str


class GatewayConfig(BaseModel, frozen=True):
    model_list: tuple[ConfiguredModel, ...] = ()


GATEWAY_CONFIG_PATH: Final = Path(
    os.environ.get(
        "E2E_GATEWAY_CONFIG",
        str(Path(__file__).resolve().parent.parent / "gateway" / "stage_mirror_ci_config.yml"),
    )
)
CONFIGURED_MODELS: Final = tuple(
    sorted(
        {
            entry.model_name
            for entry in GatewayConfig.model_validate(yaml.safe_load(GATEWAY_CONFIG_PATH.read_text())).model_list
        }
    )
)


class TestConfigModelsReady:
    @pytest.mark.covers("other.lifecycle.startup.config_loads")
    @meta(Subject(domain=Domain.DEPLOY_OPS, route=Route.HEALTH))
    def test_every_configured_model_is_listed(self, client: OtherClient) -> None:
        assert CONFIGURED_MODELS, f"{GATEWAY_CONFIG_PATH} declares no model_list entries"
        served: Final = {entry.id for entry in unwrap(client.list_models_as(MASTER_KEY)).data}
        missing: Final = sorted(set(CONFIGURED_MODELS) - served)
        assert not missing, (
            f"model groups declared in {GATEWAY_CONFIG_PATH.name} are not loaded on the proxy: {missing}"
        )

    @pytest.mark.covers("other.lifecycle.startup.env_vars_resolved")
    @meta(Subject(domain=Domain.DEPLOY_OPS, route=Route.HEALTH))
    @pytest.mark.parametrize("model", CONFIGURED_MODELS)
    def test_configured_model_answers_health_check(self, client: OtherClient, model: str) -> None:
        health: Final = unwrap(client.model_health(model))
        errors: Final = [endpoint.error for endpoint in health.unhealthy_endpoints]
        assert health.unhealthy_count == 0, f"{model} has {health.unhealthy_count} unhealthy deployment(s): {errors}"
        assert health.healthy_count >= 1, f"{model} has no healthy deployment"
