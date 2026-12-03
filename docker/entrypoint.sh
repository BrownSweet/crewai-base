#!/bin/sh
set -eu
umask 077
# Internal endpoints are fixed; local development host/port settings must not override the proxy contract.
export API_HOST=127.0.0.1 API_PORT=8000
mkdir -p "${DATA_DIR:-/app/data}" "${UPLOAD_DIR:-/app/uploads}"
if [ "${AUTO_MIGRATE:-1}" = "1" ]; then
    crewai-base db-upgrade
fi
exec "$@"
