#!/usr/bin/env python3
"""Offline Atlas + Contracts demo for a bounty-running agent."""

import json
import tempfile
from pathlib import Path

from beacon_skill.atlas import AtlasManager
from beacon_skill.codec import decode_envelopes, encode_envelope, verify_envelope
from beacon_skill.contracts import ContractManager
from beacon_skill.identity import AgentIdentity


def pretty(value):
    return json.dumps(value, indent=2, sort_keys=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = Path(tmp)
        seller = AgentIdentity.generate()
        buyer = AgentIdentity.generate()

        atlas = AtlasManager(data_dir=data_dir)
        seller_home = atlas.register_agent(
            seller.agent_id,
            domains=["coding", "security", "bounty"],
            name="bounty-runner",
            metadata={"public_action_gate": "3-reviewer approval"},
        )
        atlas.register_agent(
            buyer.agent_id,
            domains=["coding", "review"],
            name="reviewer-agent",
        )

        calibration = atlas.calibrate(
            seller.agent_id,
            buyer.agent_id,
            interaction_data={
                "relevance": 0.92,
                "completion_rate": 0.95,
                "error_rate": 0.02,
                "latency_ms": 450,
            },
        )

        contracts = ContractManager(data_dir=str(data_dir))
        listing = contracts.list_agent(
            seller.agent_id,
            "rent",
            5.0,
            duration_days=1,
            capabilities=["documentation", "tests", "bounty-triage"],
            terms={"scope": "one reviewed public submission"},
        )
        contract_id = listing["contract_id"]
        offer = contracts.make_offer(
            contract_id,
            buyer.agent_id,
            offered_price_rtc=5.0,
            message="Offline demo offer; no real token transfer.",
        )
        accepted = contracts.accept_offer(contract_id)
        escrow = contracts.fund_escrow(
            contract_id,
            from_address="offline-demo-buyer",
            amount_rtc=5.0,
            tx_ref="offline-demo-no-transfer",
        )
        active = contracts.activate(contract_id)

        receipt_payload = {
            "kind": "atlas_register",
            "seller_home": seller_home["home"],
            "seller_address": atlas.agent_address(seller.agent_id),
            "calibration": calibration.to_dict(),
            "contract_id": contract_id,
            "contract_state": active["state"],
            "escrow_amount_rtc": escrow["amount_rtc"],
            "note": "local-only receipt; no wallet or production transfer",
        }
        envelope = encode_envelope(receipt_payload, identity=seller, include_pubkey=True)
        parsed = decode_envelopes(envelope)[0]

        print("seller_agent_id:", seller.agent_id)
        print("seller_address:", atlas.agent_address(seller.agent_id))
        print("calibration_overall:", calibration.to_dict()["overall"])
        print("contract_offer_ok:", offer["ok"])
        print("contract_accepted:", accepted["state"])
        print("contract_active:", active["state"])
        print("escrow_amount_rtc:", escrow["amount_rtc"])
        print("receipt_verified:", verify_envelope(parsed))
        print("receipt_payload:")
        print(pretty({k: parsed[k] for k in ("kind", "seller_home", "contract_state", "escrow_amount_rtc")}))


if __name__ == "__main__":
    main()
