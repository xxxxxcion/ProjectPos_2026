# Supermarket checkout and returns

**Project owner:** Xin Chen (陈鑫)  
**Course:** Software Engineering Practice

This repository imports a snapshot of an existing single-register Python project. The commit history begins with the import.

## Start the register

Run `python pos.py` in a writable directory with Python 3.9 or later and Tk. The register stores completed transactions in `store.json`. Use one running instance at a time.

## Try a sale and a return

1. On a fresh ledger, add two units of A and one of B. The bill is CNY 15.00.
2. Enter 20 and confirm. Receipt S001 shows CNY 5.00 in change.
3. Open S001 with Return. Add one A and confirm the CNY 4.50 refund.
4. Reopen S001 and try to return two more units of A. Only one is eligible. The register rejects the request and stock stays at 19.

## Verify

Run `python -m unittest -v`. Tests use temporary ledgers and leave the working register untouched.
