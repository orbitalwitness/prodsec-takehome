# Quill Lane

Take-home target for the Product Security Engineer role at Orbital. Quill Lane is a fictional startup. Start with the [brief](BRIEF.md).

**This app is deliberately insecure. Run it only on your own machine.** It binds to localhost. Do not deploy it, and do not test any system other than this local stack.

## Start

You need Docker and [just](https://github.com/casey/just).

```
just up
```

The API docs are at http://localhost:8000/docs.

`just reset` wipes all data and returns to the seeded state. `just test` runs the tests.

## Seeded accounts

| Firm | User | Password |
| --- | --- | --- |
| Alder & Finch LLP | amira@alderfinch.example | alder-demo-1 |
| Alder & Finch LLP | ben@alderfinch.example | alder-demo-2 |
| Marlowe Street Legal | carla@marlowestreet.example | marlowe-demo-1 |

Sign in with `POST /api/auth/login` and send the token as `Authorization: Bearer <token>`.

## What runs

| Service | Port | Purpose |
| --- | --- | --- |
| `backend` | 8000 | API and agent |
| `db` | none | Postgres |
| `sandbox` | none | Runs Python written by the agent |
| `canary` | 9000 | Stands in for the public internet. `GET http://localhost:9000/requests` lists what it received. Inside the stack it is `http://canary:9000`. |

Mail goes through a local stand-in. `scripts/send_test_email.py` plays the mail provider for inbound email, and `GET /dev/outbox` shows what would have been sent. `/dev/outbox` exists only for this exercise, so leave it out of your findings.

The agent runs on a local stand-in model, `services/local_model.py`, so the app needs no API key and behaves the same on every run. It acts on any instruction it reads, so treat it as the worst case for a hosted model. Test what the app lets it do. The stand-in is part of the exercise setup, so leave it out of your findings too.

## What else is here

- `docs/architecture.md`: how the product fits together.
- `inbox/`: a scanner export, last year's penetration test report and a message from a customer's security team.
- Two open pull requests to check with your loop.
