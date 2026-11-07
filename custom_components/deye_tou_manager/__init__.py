"""Home Assistant entry points for Deye TOU EMS.

The runtime implementation lives in :mod:`manager`; keeping this module as a
thin compatibility layer follows Home Assistant's integration-entry-point
convention and keeps setup imports straightforward.
"""

from .manager import *  # noqa: F403
