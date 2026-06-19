#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
#  start-loopspot — Safe startup for deb-tower VM
#  Checks prerequisites, boots VM, waits for SSH, reports IP.
# ═══════════════════════════════════════════════════════════════════

set -euo pipefail

# ── Config ─────────────────────────────────────────────────────────
VM_NAME="deb-tower"
VBOX="/usr/bin/VBoxManage"
VM_USER="solo"
SSH_PORT="2222"
SSH_USER="root"
SSH_HOST="127.0.0.1"
LOG_FILE="${HOME}/Desktop/start-loopspot.log"
BOOT_TIMEOUT=120          # seconds to wait for VM to be reachable
POLL_INTERVAL=5

# ── Helpers ────────────────────────────────────────────────────────
log()  { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG_FILE"; }
err()  { echo "[$(date '+%H:%M:%S')] ERROR: $*" | tee -a "$LOG_FILE" >&2; }

ask()  {
  local prompt="$1"
  local REPLY
  while true; do
    read -r -p "$prompt [y/N] " REPLY
    case "$REPLY" in
      [yY]|[yY][eE][sS]) return 0 ;;
      ""|[nN]|[nN][oO])  return 1 ;;
      *) echo "  Please answer y (yes) or n (no)." ;;
    esac
  done
}

vm_state() {
  $VBOX showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
    | grep '^VMState=' | cut -d'"' -f2
}

# ── Main ───────────────────────────────────────────────────────────
clear
echo "══════════════════════════════════════════════════"
echo "  Safe Start: deb-tower VM"
echo "══════════════════════════════════════════════════"
echo ""

# ── Step 1: Check VirtualBox ──────────────────────────────────────
if [ ! -x "$VBOX" ]; then
  err "VBoxManage not found at $VBOX"
  exit 1
fi

# ── Step 2: Check VM exists ───────────────────────────────────────
if ! $VBOX showvminfo "$VM_NAME" &>/dev/null; then
  err "VM '$VM_NAME' does not exist."
  exit 1
fi

# ── Step 3: Check current state ───────────────────────────────────
current_state=$(vm_state)
log "VM '$VM_NAME' current state: ${current_state:-unknown}"

case "$current_state" in
  running|aborted|saved)
    if ask "VM is currently '$current_state'. Reset and restart?"; then
      log "Sending poweroff..."
      $VBOX controlvm "$VM_NAME" poweroff 2>/dev/null || true
      sleep 5
    else
      log "Aborting — VM is in state: $current_state"
      exit 1
    fi
    ;;
  poweroff|"")
    log "VM is off — good to start."
    ;;
  *)
    err "Unexpected VM state: $current_state"
    exit 1
    ;;
esac

# ── Step 4: Start the VM ──────────────────────────────────────────
log "Starting VM '$VM_NAME'..."
$VBOX startvm "$VM_NAME" --type headless 2>&1 | tee -a "$LOG_FILE"

# Quick check that startvm didn't immediately fail
sleep 2
new_state=$(vm_state)
if [ "$new_state" != "running" ]; then
  err "VM failed to start (state=$new_state)."
  exit 1
fi

log "VM is starting (state=running). Waiting for SSH..."

# ── Step 5: Wait for SSH ──────────────────────────────────────────
elapsed=0
SSH_READY=false
while [ $elapsed -lt $BOOT_TIMEOUT ]; do
  if ssh -o StrictHostKeyChecking=no -o ConnectTimeout=3 \
       -o BatchMode=yes -p "$SSH_PORT" \
       "${SSH_USER}@${SSH_HOST}" exit 2>/dev/null; then
    SSH_READY=true
    break
  fi
  sleep "$POLL_INTERVAL"
  elapsed=$((elapsed + POLL_INTERVAL))
  printf "  Waiting for SSH... %ds/%ds\r" "$elapsed" "$BOOT_TIMEOUT"
done
echo ""

if [ "$SSH_READY" = false ]; then
  err "SSH not reachable after ${BOOT_TIMEOUT}s."
  if ask "Keep VM running (you can SSH manually later)?"; then
    log "VM left running. Check manually: ssh -p $SSH_PORT ${SSH_USER}@${SSH_HOST}"
  else
    log "Powering off VM..."
    $VBOX controlvm "$VM_NAME" poweroff 2>/dev/null || true
  fi
  exit 1
fi

# ── Step 6: Show VM network info (optional) ───────────────────────
log "SSH reachable! Getting network info..."
VM_IP=$(ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 \
         -p "$SSH_PORT" "${SSH_USER}@${SSH_HOST}" \
         "ip -4 addr show scope global 2>/dev/null \
          | grep inet | awk '{print \$2}' | head -1" 2>/dev/null || echo "unavailable")

# ── Done ───────────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════"
echo "  VM is UP"
echo "══════════════════════════════════════════════════"
echo "  Name:      $VM_NAME"
echo "  State:     $(vm_state)"
echo "  SSH:       ssh -p $SSH_PORT ${SSH_USER}@${SSH_HOST}"
echo "  VM IP:     ${VM_IP:-unknown}"
echo "  Tunnel:    ssh -L 8080:127.0.0.1:8080 -p $SSH_PORT ${SSH_USER}@${SSH_HOST}"
echo "══════════════════════════════════════════════════"
log "=== START COMPLETE ==="
