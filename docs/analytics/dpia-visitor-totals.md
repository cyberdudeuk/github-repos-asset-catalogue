# Data protection impact assessment: catalogue visitor totals

| | |
|---|---|
| Processing | A cookie-free counter that adds one to a daily total each time a page of the GitHub Repos Asset Catalogue opens, and to a "helped" or "did not help" total when someone answers the question at the foot of a page |
| Controller | The owner of the catalogue, as an individual (a personal, unpaid project; not on behalf of any employer) |
| Prepared | 30 November 2026, with the counter built and switched off (R91, D-LISTEN-01) |
| Status | **Owner sign-off: pending** |
| Review date | 1 March 2027, or earlier if anything below changes |

The counter must stay switched off until the owner signs this assessment off. `python3 -I build/analytics/listen.py` fails if `build/analytics/counter.json` is switched on while the status line above still says "pending", and the page check P-69 fails if the page could send anything while the counter is off.

The design is the one already assessed for Amplify's totals counter (its O18), reused so there is one pattern to maintain. The catalogue's audience is adults in the public sector and anyone interested in public code, so the Children's code does not apply here.

## 1. Why a DPIA, and what decision it supports

Strictly, a DPIA is required only for processing likely to be high risk, and totals that relate to nobody are not. It is written anyway because the request to the counter carries an IP address to a third party, and because the catalogue has said until now that it sends nothing anywhere. The aim is to see which pages are used and which help, so the owner can decide what to improve, simplify, merge or remove, and so the backlog is ranked on evidence rather than guesses.

## 2. What happens, step by step

1. A visitor opens a page of the catalogue, for example `#catalogue`.
2. If the counter is switched on, the browser does not send Global Privacy Control or Do Not Track, and the visitor has not chosen "Don't count my visits", the page sends one HTTPS request to the counter database's API. The request body is `{"v": "catalogue", "k": "view"}`. It is sent with credentials omitted (no cookies) and no referrer.
3. If the visitor answers "Did this page help you?", the page sends one more request: `{"v": "catalogue", "k": "yes"}` or `"no"`.
4. The database checks the page is one of the catalogue's 69 pages and the kind is one of three. If so it adds 1 to that total for today's UTC date. Otherwise it does nothing.
5. Opening "Help shape the catalogue" asks the database for the totals of the last 28 days. They are shown there for anyone to see.

What is stored: rows of `(date, page, kind, total)`. Nothing else.

What is never collected or stored by the catalogue: cookies; device storage used for counting; IP address; browser or device details; referrer; a time finer than a date; any identifier, hash or fingerprint; anything typed into the catalogue, including searches.

The only thing kept in the visitor's browser is their own "Don't count my visits" choice, because they asked for it.

The feedback form behind "Tell us more" is a GitHub issue form. It is public, shows the person's GitHub username, and is governed by GitHub's terms, not by this counter. The form and the page both say so before anyone writes anything.

## 3. Personal data in the flow

The totals are not personal data: they cannot relate to anyone.

The request is the only point where personal data is touched. Like any web request, it carries the visitor's IP address to the database host, Supabase, which acts as the catalogue's processor. Supabase's API gateway logs requests, including IP addresses, for a short period (about 1 day on the free plan) under its own terms. The catalogue never receives or stores those logs.

- Lawful basis for that transient processing: legitimate interests (UK GDPR Article 6(1)(f)), namely knowing which parts of a free public resource are used and useful.
- Balancing test: no identifier is kept, nothing is linked across visits, there is no profiling, advertising or sharing, opting out is one click, and browser privacy signals are honoured automatically.

PECR: counting reads and writes nothing on the visitor's device, so regulation 6 is not engaged. The opt-out choice is stored only because the visitor asked for it, so it is strictly necessary.

## 4. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation | Residual |
|---|---|---|---|---|
| IP addresses seen by the database host | Certain | Low | Processor terms, London region, short log retention, nothing kept by the catalogue | Low |
| Someone inflates the totals (the publishable key is public by design) | Possible | Low | Known pages and kinds only, a cap per total, and the page says totals are a rough guide, not people | Accepted |
| The counter grows into tracking over time | Possible | High | P-69 fails if the security policy allows anything but the one counter address, if a foreign address or secret key is accepted, or if do-not-track browsers are counted. `listen.py` refuses to switch on before sign-off | Low |
| Counter outage breaks the page | Unlikely | Medium | Requests are fire-and-forget and errors are swallowed; the totals panel shows a plain message | Low |
| The secret service key leaks into the page | Unlikely | High | Only a publishable key is accepted (P-69, `listen.py`). Row-level security is on, and the table is reachable only through two functions | Low |
| The catalogue's statement that it "sends nothing anywhere" becomes untrue | Certain once switched on | Medium | The totals panel, the accessibility and privacy wording and this document change with the counter's state; the security policy changes in the same build | Low |
| People write personal details in the public feedback form | Possible | Medium | The form and page warn first; the automatic first reply asks people to edit anything personal out, and the maintainers hide it | Low |

## 5. The strongest case against, stated first

- **The catalogue has been "nothing leaves this page" until now.** That is a real trust signal for security-minded readers in government, and its own security policy (connect-src 'none') is part of its pitch. Switching the counter on weakens that claim, even though only totals are sent. The alternative is to leave it off and rely on the feedback question, the issue forms and GitHub's own repository traffic figures, at the cost of knowing far less.
- **Third party.** The visitor's IP address reaches a US-headquartered company's infrastructure, even though the data stays in the London region. Supabase's data processing agreement covers international transfers. A self-hosted counter would avoid that, but it needs a server the catalogue does not have.
- **Small numbers and base rates.** The catalogue may see tens of visits a day. Totals will be noisy, easy to over-read and easy to inflate. "Did this help?" answers are self-selected: people with strong views answer more.

## 6. Retention

Daily totals are kept until the review date. At review the owner decides whether to keep, aggregate to monthly, or delete them. Request logs are kept by Supabase under its terms. The catalogue keeps no logs.

## 7. Switching on and off

See `build/analytics/counter.json` (`switch_on`, `switch_off`) and `docs/analytics/schema.sql`. Switching off is immediate on the next publish: with an empty endpoint the page sends nothing anywhere and its security policy goes back to connect-src 'none'.

## 8. Sign-off

To switch the counter on, the owner replaces the status line at the top with `Owner sign-off: signed <date>`, having read sections 4 and 5.
