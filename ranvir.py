import streamlit as st
import hashlib, json, time
from dataclasses import dataclass
from typing import List, Dict

# ---------- Minimal blockchain for supply chain ----------
def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def header_hash(index: int, ts: int, prev: str, nonce: int, tx: Dict) -> str:
    payload = json.dumps(
        {"index": index, "ts": ts, "prev": prev, "nonce": nonce, "tx": tx},
        sort_keys=True, separators=(",", ":")
    )
    return sha256_hex(payload)

DIFFICULTY_ZEROS = 3  # demo-friendly PoW

ROLES = ["Farmer", "Wholesaler", "Distributor", "Retailer", "Customer"]  # classroom roles

@dataclass
class Block:
    index: int
    ts: int
    prev: str
    tx: Dict
    nonce: int = 0
    def hash(self) -> str:
        return header_hash(self.index, self.ts, self.prev, self.nonce, self.tx)

def mine(block: Block, zeros: int = DIFFICULTY_ZEROS, max_iters: int = 5_000_000) -> str:
    target = "0" * zeros
    tries = 0
    block.nonce = 0
    while tries < max_iters:
        h = block.hash()
        if h.startswith(target):
            return h
        block.nonce += 1
        tries += 1
        if block.nonce % 100_000 == 0:
            block.ts = int(time.time())
    # Fallback for slow machines: relax difficulty by 1
    target = "0" * max(zeros - 1, 1)
    while True:
        h = block.hash()
        if h.startswith(target):
            return h
        block.nonce += 1
        if block.nonce % 100_000 == 0:
            block.ts = int(time.time())

def make_genesis() -> Block:
    g = Block(
        index=0, ts=int(time.time()), prev="0"*64,
        tx={"role":"system","product_id":"GENESIS","action":"chain start","location":"N/A","ts":int(time.time())},
        nonce=0
    )
    # Light PoW for genesis
    target = "0"*2
    while True:
        if g.hash().startswith(target):
            return g
        g.nonce += 1

def valid_chain(chain: List[Block], zeros: int = DIFFICULTY_ZEROS) -> bool:
    if not chain:
        return False
    for i, b in enumerate(chain):
        h = b.hash()
        if i == 0:
            if b.prev != "0"*64 or not h.startswith("0"*2):
                return False
        else:
            if b.prev != chain[i-1].hash() or not h.startswith("0"*zeros):
                return False
    return True

# ---------- Streamlit UI ----------
st.set_page_config(page_title="Blockchain Supply Chain Tracker", page_icon="🚚", layout="centered")

# Per-session chain state
if "chain" not in st.session_state:
    st.session_state.chain = [make_genesis()]

st.title("🚚 Blockchain-based Supply Chain Tracker")
st.caption("Log each step (Farmer → Wholesaler → Distributor → Retailer → Customer). Each event is mined into a block. Search a Product ID to see its full journey.")

with st.sidebar:
    st.subheader("Settings")
    dz = st.number_input("Difficulty (leading zeros)", min_value=1, max_value=6, value=DIFFICULTY_ZEROS, step=1)  # select difficulty [web:75]
    if st.button("Validate chain"):
        st.success(f"Chain valid: {valid_chain(st.session_state.chain, zeros=dz)}")

# Add a supply-chain event (immediate mining, no pending)
st.header("Add Supply-Chain Event")
c1, c2 = st.columns(2)
with c1:
    role = st.selectbox("Role", options=ROLES, index=0)  # role selector [web:75]
    product_id = st.text_input("Product ID", placeholder="e.g., MANGO-001")  # id input [web:26]
with c2:
    action = st.text_input("Action (what happened?)", placeholder="e.g., Harvested, Packed, Shipped")  # action
    location = st.text_input("Location", placeholder="e.g., Nashik, IN")  # location

notes = st.text_area("Notes (optional)", placeholder="Batch no, temperature, handling notes, etc.")

if st.button("Add event (mine new block)", type="primary"):
    pid = product_id.strip()
    act = action.strip()
    loc = location.strip()
    if not pid or not act:
        st.error("Product ID and Action are required.")
    else:
        prev_hash = st.session_state.chain[-1].hash()
        tx = {
            "role": role,
            "product_id": pid,
            "action": act,
            "location": loc or "N/A",
            "notes": notes.strip(),
            "ts": int(time.time())
        }
        blk = Block(index=len(st.session_state.chain), ts=int(time.time()), prev=prev_hash, tx=tx)
        mine(blk, zeros=dz)  # PoW demonstration [web:21]
        st.session_state.chain.append(blk)
        st.success(f"Event recorded for {pid} in block #{blk.index}")

st.markdown("---")

# Track a product journey
st.header("Track Product Journey")
lookup = st.text_input("Enter Product ID to view journey", placeholder="e.g., MANGO-001")  # search input [web:26]
if lookup:
    q = lookup.strip()
    # Gather all matching events
    events = [b for b in st.session_state.chain if b.index != 0 and b.tx.get("product_id") == q]
    # Sort by timestamp ascending
    events.sort(key=lambda b: b.tx.get("ts", b.ts))
    if events:
        st.success(f"Found {len(events)} event(s) for {q}.")
        # Simple in-app timeline (top-to-bottom)
        for idx, b in enumerate(events, start=1):
            st.write(f"{idx}. {b.tx.get('role')} • {b.tx.get('action')} • {b.tx.get('location','N/A')} • {b.tx.get('ts')}")
            with st.expander("Details"):
                st.json({
                    "block": b.index,
                    "hash": b.hash(),
                    "prev_hash": b.prev,
                    "timestamp": b.ts,
                    "tx": b.tx
                })
    else:
        st.warning("No events found for that Product ID.")
else:
    st.info("Enter a Product ID to see its journey.")

st.markdown("---")

# Global timeline and chain validity
ok = valid_chain(st.session_state.chain, zeros=dz)
st.subheader(f"All Blocks (valid: {'Yes' if ok else 'No'}) — newest first")
for b in reversed(st.session_state.chain):
    st.write(f"Block #{b.index} • hash {b.hash()[:12]}…")
    with st.expander("Details"):
        st.json({
            "index": b.index,
            "timestamp": b.ts,
            "prev_hash": b.prev,
            "hash": b.hash(),
            "nonce": b.nonce,
            "tx": b.tx
        })
