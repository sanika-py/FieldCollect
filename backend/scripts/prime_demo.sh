#!/bin/bash
# Resets the demo data and runs verification, reconciliation and recommendations so the live demo is in its clean primed state.
cd /app/backend && set -a && . ./.env && set +a
API=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)
J='Content-Type: application/json'
curl -s -c /tmp/aj -X POST $API/api/v1/auth/login -H "$J" -d "{\"email\":\"admin@demo.fieldcollect\",\"password\":\"$SEED_PASSWORD_ADMIN\"}" -o /dev/null
curl -s -b /tmp/aj -X POST $API/api/v1/admin/seed/reset -H "$J" -d '{}' -o /dev/null -w "reset %{http_code}\n"
curl -s -c /tmp/mj -X POST $API/api/v1/auth/login -H "$J" -d "{\"email\":\"manager@demo.fieldcollect\",\"password\":\"$SEED_PASSWORD_MANAGER\"}" -o /dev/null
for id in $(curl -s -b /tmp/mj "$API/api/v1/borrowers?limit=50" | python3 -c "import sys,json;[print(b['id']) for b in json.load(sys.stdin)['items']]"); do
  curl -s -b /tmp/mj -X POST $API/api/v1/verification/run -H "$J" -d "{\"borrower_id\":\"$id\"}" -o /dev/null
done
curl -s -b /tmp/mj -X POST $API/api/v1/reconciliation/run -H "$J" -d '{}' -o /dev/null
curl -s -b /tmp/mj -X POST $API/api/v1/recommendations/run -H "$J" -d '{}'; echo
