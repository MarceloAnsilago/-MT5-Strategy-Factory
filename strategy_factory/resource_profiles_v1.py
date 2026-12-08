"""Versioned E.4 resource contract. Closed allowlist, unchanged modeled units."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json

VERSION = 'sf-resource-contract-1'
FACADE = 'sf-profiled-operations-1'
UNITS = ('modeled_records', 'synthetic_work', 'modeled_entries', 'canonical_reserved_bytes', 'cumulative_synthetic_work')

@dataclass(frozen=True)
class Profile:
    identity: str
    limits: tuple
    version: str = VERSION
    units: tuple = UNITS
    origin: str = 'SF-O12.8E.3 + SF-O12.8E.4 authorization'
    revision: str = '1'
    facade: str = FACADE
    policies: tuple = ('B-only', 'full-audit', 'conservative-coexistence', 'no-budget-reset')
    guards: tuple = ('JSON-1MiB', 'Tape-128', 'references-4096', 'source-historical', 'physical-checkpoints')

    @property
    def canonical_hash(self):
        raw=json.dumps(asdict(self),sort_keys=True,separators=(',', ':'),ensure_ascii=False,allow_nan=False).encode('utf8')
        return sha256(raw).hexdigest()

REFERENCE = Profile('historical-reference-1', (256, 2000000, 100000, 1048576, 2000000))
BALANCED = Profile('balanced-experimental-1', (1024, 4000000, 200000, 4194304, 64000000))

def admit(profile):
    if type(profile) is not Profile or type(profile.limits) is not tuple or len(profile.limits)!=5:
        raise ValueError('complete typed resource profile required')
    if any(type(x) is not int or x<=0 for x in profile.limits):
        raise ValueError('positive integer resource limits required')
    # No caller-defined overrides, including superficially valid larger profiles.
    if profile not in (REFERENCE, BALANCED):
        raise ValueError('unknown, incompatible, altered or unapproved profile')
    return profile
