# Demo walkthrough (2 minutes)

1. `./scripts/run_demo.sh 8080` → open http://localhost:8080.
2. See seeded stats (5 tickets) and tickets with priority/sentiment badges.
3. Click the refund ticket (Mona Ali): AI summary, Frustrated sentiment, Billing Team routing,
   and a suggested reply waiting for human approval.
4. Edit the draft if you like → **Approve & send** → status becomes `waiting_customer`.
5. Submit a new message: *“URGENT app crash error, not working, I am frustrated”* →
   created as Technical Support / Critical / Frustrated with a KB-grounded draft.
6. Try an Arabic message: *“حسابي مقفول ومش قادر ادخل”* → Account Team, language `ar`.
7. Check Analytics: counts by category/priority/sentiment/department + automation stats.
8. `./scripts/run_tests.sh` → 16 tests.
