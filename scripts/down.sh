#!/usr/bin/env bash
set -euo pipefail

PROFILE="${PROFILE:-k8s-demo}"
minikube delete -p "$PROFILE"
