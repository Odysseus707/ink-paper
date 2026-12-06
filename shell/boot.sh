#!/bin/bash
# Ink & Paper: the little readout printed when a terminal opens.
# Pure bash + /proc, so it adds no noticeable delay. Arg 1: shell label, e.g. "bash 5.3".

F=$'\e[2m' R=$'\e[31m' N=$'\e[0m'

os=$( . /etc/os-release 2>/dev/null; echo "${NAME%% *} ${VERSION_ID}" ); os=${os:0:15}
read -r up _ </proc/uptime; up=${up%.*}
if (( up >= 86400 )); then up="$((up / 86400))d $((up % 86400 / 3600))h"
else up="$((up / 3600))h $((up % 3600 / 60))m"; fi

cpu=$(grep -m1 "model name" /proc/cpuinfo | cut -d: -f2)
cpu=$(sed -E 's/\((R|TM)\)//g; s/ [0-9]+-Core Processor//; s/AMD Ryzen [0-9]+ //; s/Intel Core //; s/ CPU @.*//; s/^ +//' <<<"$cpu")
cpu=${cpu:0:14}

temp="--"
for h in /sys/class/hwmon/hwmon*; do
    case $(<"$h/name") in k10temp|coretemp|zenpower|cpu_thermal)
        [[ -r $h/temp1_input ]] && temp="$(( $(<"$h/temp1_input") / 1000 ))°C"; break ;;
    esac
done 2>/dev/null

while read -r k v _; do
    case $k in MemTotal:) mt=$v ;; MemAvailable:) ma=$v ;; esac
done </proc/meminfo
used=$(( mt - ma ))
g10=$(( used / 104857 ))   # tenths of a GiB
ram="$(( used * 100 / mt ))%  $(( g10 / 10 )).$(( g10 % 10 ))/$(( (mt + 524288) / 1048576 ))G"

disk=$(df --output=pcent / 2>/dev/null | tail -1 | tr -d ' ')
kern=$(uname -r); kern=${kern%%-*}
shell=${1:-bash ${BASH_VERSION%.*}}

# dot-matrix "I&P", 5 rows tall
logo=(
    "▪▪▪  ▪▪   ▪▪▪▪"
    " ▪  ▪  ▪  ▪  ▪"
    " ▪   ▪▪ ▪ ▪▪▪▪"
    " ▪  ▪  ▪  ▪   "
    "▪▪▪  ▪▪ ▪ ▪   "
)
rows=(
    "${R}■${N}${F} PNL-00 // TERMINAL${N}"
    "$(printf "${F}┃${N} ${F}%-6s${N}%-16s ${F}┃${N} ${F}%-5s${N}%s" OS "$os" UP "$up")"
    "$(printf "${F}┃${N} ${F}%-6s${N}%-16s ${F}┃${N} ${F}%-5s${N}%s" CPU "$cpu" TEMP "$temp")"
    "$(printf "${F}┃${N} ${F}%-6s${N}%-16s ${F}┃${N} ${F}%-5s${N}%s" RAM "$ram" DISK "$disk")"
    "$(printf "${F}┃${N} ${F}%-6s${N}%-16s ${F}┃${N} ${F}%-5s${N}%s" SHELL "$shell" KERN "$kern")"
)
# visible width of the info column, so the logo lines up
width=42
cols=${COLUMNS:-$(tput cols 2>/dev/null || echo 80)}
echo
for i in "${!rows[@]}"; do
    line=${rows[i]}
    plain=$(sed -E 's/\x1b\[[0-9;]*m//g' <<<"$line")
    if (( cols >= width + 20 )); then
        printf '%s%*s    %s\n' "$line" $(( width - ${#plain} )) "" "${logo[i]}"
    else
        printf '%s\n' "$line"
    fi
done
echo
