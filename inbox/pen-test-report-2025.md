# Quill Lane web application penetration test

Harrow Point Security (fictional) · Tested 1 to 5 December 2025 · Grey-box test of the API using two test firms

## Summary

| ID | Title | Rating |
| --- | --- | --- |
| QL-01 | No brute-force protection on sign-in | High |
| QL-02 | Report Markdown is not validated before export | Medium |
| QL-03 | API allows requests from any origin | Medium |
| QL-04 | Sequential report numbers | Low |
| QL-05 | API documentation is publicly reachable | Low |
| QL-06 | Sessions last 12 hours | Informational |

No critical findings were identified.

## QL-01: No brute-force protection on sign-in (High)

We made 500 failed sign-in attempts against one account with no lockout or delay.

Recommendation: limit failed attempts per account.

## QL-02: Report Markdown is not validated before export (Medium)

`PUT /api/reports/{id}` accepts any Markdown, which is passed to the Word converter. We confirmed that image references reach the converter. Remote images are removed. The impact appears limited to a user's own report, because a user can only edit reports at their own firm.

Recommendation: validate Markdown on save.

## QL-03: API allows requests from any origin (Medium)

The API returns `Access-Control-Allow-Origin: *`.

Recommendation: restrict origins to the application's own domains.

## QL-04: Sequential report numbers (Low)

Report numbers are sequential, so an attacker can count them. We tested `GET /api/reports/{id}` from a second firm and access was correctly denied.

Recommendation: consider random identifiers.

## QL-05: API documentation is publicly reachable (Low)

`/docs` and `/openapi.json` need no sign-in.

Recommendation: remove them from production.

## QL-06: Sessions last 12 hours (Informational)

Consider a shorter session for a legal product.
