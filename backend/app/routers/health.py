from fastapi import APIRouter, Response, status

from app.routers.dependencies import HealthServiceDep
from app.schemas.health import HealthRead, ReadinessRead

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def get_health() -> HealthRead:
    """Report that the process is running."""
    return HealthRead()


@router.get("/ready", responses={503: {"model": ReadinessRead}})
def get_readiness(service: HealthServiceDep, response: Response) -> ReadinessRead:
    """Report whether PostgreSQL and Redis are reachable."""
    readiness = service.readiness()
    if readiness.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return readiness
