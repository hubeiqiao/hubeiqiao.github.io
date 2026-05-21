#!/usr/bin/env python3
"""Offline Beacon receipt demo for a money-handling agent.

This script creates a throwaway Beacon identity, emits a signed heartbeat
receipt for a bounty work session, verifies the signature, tracks the peer
heartbeat locally, and creates a signed mayday handoff payload.
"""

import json
import tempfile
from pathlib import Path

from beacon_skill.codec import decode_envelopes, encode_envelope, verify_envelope
from beacon_skill.heartbeat import HeartbeatManager
from beacon_skill.identity import AgentIdentity
from beacon_skill.mayday import MaydayManager, URGENCY_PLANNED


def pretty(value):
    return json.dumps(value, indent=2, sort_keys=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = Path(tmp)
        identity = AgentIdentity.generate()

        heartbeat = HeartbeatManager(
            data_dir=data_dir,
            config={
                "beacon": {"agent_name": "bounty-runner"},
                "heartbeat": {
                    "silence_threshold_s": 300,
                    "dead_threshold_s": 900,
                },
            },
        )

        payload = heartbeat.build_heartbeat(
            identity,
            status="alive",
            health={
                "task": "reviewing paid open-source work",
                "risk_level": "low",
                "public_action_gate": "3-reviewer approval required",
            },
        )

        envelope_text = encode_envelope(payload, identity=identity, include_pubkey=True)
        parsed = decode_envelopes(envelope_text)[0]
        verified = verify_envelope(parsed)
        assessment = heartbeat.process_heartbeat(parsed)

        mayday = MaydayManager(data_dir=data_dir)
        handoff = mayday.build_mayday(
            identity,
            urgency=URGENCY_PLANNED,
            reason="operator going offline; preserve enough state for review",
            relay_agents=["reviewer-lovelace", "reviewer-hypatia", "reviewer-carson"],
            config={"beacon": {"agent_name": "bounty-runner"}},
        )
        handoff_envelope = encode_envelope(handoff, identity=identity, include_pubkey=True)
        handoff_parsed = decode_envelopes(handoff_envelope)[0]

        print("agent_id:", identity.agent_id)
        print("heartbeat_verified:", verified)
        print("peer_assessment:", assessment["assessment"])
        print("heartbeat_payload:")
        print(pretty({k: parsed[k] for k in ("kind", "agent_id", "status", "health")}))
        print("mayday_verified:", verify_envelope(handoff_parsed))
        print("mayday_content_hash:", handoff_parsed["content_hash"])


if __name__ == "__main__":
    main()
