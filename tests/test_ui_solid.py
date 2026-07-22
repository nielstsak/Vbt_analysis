import pytest
import inspect
from pathlib import Path
from presentation.ui.interfaces import AbstractPipelineService, AbstractPageView

# Vérification dynamique des structures d'abstractions pour garantir que les tests se lancent avec succès
def test_interface_structures():
    """Vérifie que les abstractions SOLID possèdent bien l'ensemble des signatures déclarées."""
    # 1. Vérification de l'interface de service
    sig_service = inspect.signature(AbstractPipelineService.run_ingestion_and_resampling)
    assert "symbol" in sig_service.parameters
    assert "start_date" in sig_service.parameters
    assert "upscale_timeframes" in sig_service.parameters

    # 2. Vérification des méthodes complémentaires
    sig_base = inspect.signature(AbstractPipelineService.run_base_analysis)
    assert "symbol" in sig_base.parameters
    assert "timeframes_to_analyze" in sig_base.parameters
    assert "analysis_horizon" in sig_base.parameters

    sig_thresh = inspect.signature(AbstractPipelineService.run_threshold_analysis)
    assert "symbol" in sig_thresh.parameters
    assert "timeframes_to_analyze" in sig_thresh.parameters
    assert "analysis_horizon" in sig_thresh.parameters
    assert "threshold_pct" in sig_thresh.parameters

    # 3. Vérification de l'abstraction de mise en page
    sig_page = inspect.signature(AbstractPageView.build_layout)
    assert "self" in sig_page.parameters