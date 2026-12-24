# CPU budget for batch jobs (source this file in every launcher). Measured 2026-12-23: OpenBLAS and numba each start 24 threads
# per process by default (threadpoolctl), so 5 concurrent jobs reached load 43 on 24 hardware threads, CPU pressure 21-34%.
# Maths libraries get THREADS_PER_JOB threads (default 1); a job's parallelism comes from its own process pool.
# Network download pools are not affected (they wait on I/O).
export OMP_NUM_THREADS=${THREADS_PER_JOB:-1} OPENBLAS_NUM_THREADS=${THREADS_PER_JOB:-1} MKL_NUM_THREADS=${THREADS_PER_JOB:-1} \
       NUMEXPR_NUM_THREADS=${THREADS_PER_JOB:-1} NUMBA_NUM_THREADS=${THREADS_PER_JOB:-1} VECLIB_MAXIMUM_THREADS=${THREADS_PER_JOB:-1}

# Admission rule: wait while the machine is over budget (1-minute load > LOAD_MAX or CPU pressure 'some avg60' > PSI_MAX %).
# Mirrors the rule that the flow calibration pauses while a gate runs. Usage: cpu_admit "job name"
cpu_admit() {
  local name="${1:-job}" max_load="${LOAD_MAX:-20}" max_psi="${PSI_MAX:-15}" n=0
  while :; do
    local load psi
    load=$(cut -d' ' -f1 /proc/loadavg); psi=$(awk '/^some/{split($3,a,"="); print a[2]}' /proc/pressure/cpu)
    awk -v l="$load" -v p="$psi" -v L="$max_load" -v P="$max_psi" 'BEGIN{exit !(l <= L && p <= P)}' && return 0
    [ $((n % 10)) -eq 0 ] && echo "$(date -u +%H:%M:%S) cpu_admit: $name waits (load $load > $max_load or CPU pressure $psi% > $max_psi%)" >&2
    n=$((n + 1)); sleep 60
  done
}
