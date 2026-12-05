"""Explicit registration of implemented specialists."""

from .architect import DOMAIN as ARCHITECT
from .animator import DOMAIN as ANIMATOR
from .composer import DOMAIN as COMPOSER
from .developer import DOMAIN as DEVELOPER
from .engineer import DOMAIN as ENGINEER
from .orchestrator import DOMAIN as ORCHESTRATOR
from .scientist import DOMAIN as SCIENTIST
from .sculptor import DOMAIN as SCULPTOR

DOMAINS = {
    entry.name: entry
    for entry in (
        ARCHITECT,
        COMPOSER,
        ENGINEER,
        ANIMATOR,
        SCULPTOR,
        DEVELOPER,
        SCIENTIST,
        ORCHESTRATOR,
    )
}
