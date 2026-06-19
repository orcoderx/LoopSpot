#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════
#  shutdown-loopspot — Safe shutdown for deb-tower VM + host
#  Asks confirmation before each step, waits for VM to fully power
#  off before proceeding to host shutdown.
# ═══════════════════════════════════════════════════════════════════

set -euo pipefail

# ── Config ─────────────────────────────────────────────────────────
VM_NAME="deb-tower"
LOOPSPOT_ALIAS="loopspot"   # expects alias: ssh -L 8080:... -p 2222 root@127.0.0.1
VBOX="/usr/bin/VBoxManage"
LOG_FILE="${HOME}/Desktop/shutdown-loopspot.log"

# ── Helpers ────────────────────────────────────────────────────────
log()  { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG_FILE"; }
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

# Expand the alias so it works in non-interactive script mode
shopt -s expand_aliases
alias loopspot='ssh -L 8080:127.0.0.1:8080 -p 2222 root@127.0.0.1'

vm_state() {
  $VBOX showvminfo "$VM_NAME" --machinereadable 2>/dev/null \
    | grep '^VMState=' | cut -d'"' -f2
}

# ── Main ───────────────────────────────────────────────────────────
clear
echo "══════════════════════════════════════════════════"
echo "  Safe Shutdown: deb-tower VM  →  Host"
echo "══════════════════════════════════════════════════"
echo ""

# ── Step 1: Shut down VM ──────────────────────────────────────────
current_state=$(vm_state)
log "VM '$VM_NAME' current state: ${current_state:-unknown}"

if [ "$current_state" = "running" ]; then
  log "VM is running."
  if ask "Shut down deb-tower VM safely via SSH?"; then
    log "Sending shutdown command via SSH (loopspot)..."
    # Shut down the guest OS gracefully
    loopspot shutdown -h now 2>&1 | tee -a "$LOG_FILE" || true
    echo ""
    log "Waiting for VM to fully power off..."

    # Poll every 5 seconds, up to 2 minutes
    for i in $(seq 1 24); do
      sleep 5
      state=$(vm_state)
      printf "  [%2d/24] VM state: %s\r" "$i" "$state"
      if [ "$state" = "poweroff" ]; then
        echo ""
        log "VM has fully shut down."
        break
      fi
    done

    final_state=$(vm_state)
    if [ "$final_state" != "poweroff" ]; then
      log "WARNING: VM did not power off gracefully (state=$final_state)."
      if ask "Force power off the VM?"; then
        $VBOX controlvm "$VM_NAME" poweroff 2>/dev/null || true
        sleep 3
        log "VM powered off forcibly."
      else
        log "Aborting host shutdown — VM still running."
        echo ""
        log "=== SHUTDOWN ABORTED ==="
        exit 1
      fi
    fi
  else
    log "Skipped VM shutdown."
  fi
elif [ "$current_state" = "poweroff" ]; then
  log "VM is already off."
else
  log "VM state: $current_state (unexpected). Continuing..."
fi

# ── Step 2: Shut down host ────────────────────────────────────────
echo ""
log "Host shutdown pending."
if ask "Shut down this computer?"; then
  log "Shutting down in 3 seconds..."
  sleep 3
  log "=== SHUTTING DOWN HOST ==="
  systemctl poweroff -i
else
  log "=== SHUTDOWN COMPLETE (host left running) ==="
fi
