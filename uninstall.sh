#!/bin/bash
exec "$(dirname "$(readlink -f "$0")")/install.sh" --uninstall "$@"
