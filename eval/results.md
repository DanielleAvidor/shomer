# Evaluation summary (synthetic corpus, regression check only)

- Scam messages: 45; legitimate messages: 22 (12 contain a link or a named organization)
- Scams not reported as 'matches official' (includes 'cant verify', so not a catch rate): 45/45
- Scams hard-blocked with 'Don't click': 32/45
- Scams wrongly reported as 'matches official' (worst failure): 0
- Legitimate messages wrongly told 'Don't click' (false alarms): 0/12
- Legitimate messages told 'can't verify' (friction): 6/12
- Legitimate messages confirmed as matching the official site: 6/12
- Cases where verdict differs from expectation: 0

## Scams that are only 'can't verify' (known gaps)
- s14: shortener, no org
- s16: critic: official domain of an unrelated organization, no organization claimed
- s17: critic: organization not in directory
- s18: critic: official link plus a phone number to call
- s19: critic: gov.il is shared, only the fines service path counts
- s22: official domain but the message pressures and asks for card details: never reassure
- s90: open redirect on an official domain is not a match
- s91: dot-dot after the allowed path
- s96: official link plus a payment request is not a match
- s103: official link plus the imperative 'שלם' and an amount: not a match (found by the product-critic review, 2026-12-15)
- s104: the same without the quotation mark in ש"ח
- s105: a refund promise with an amount behind an official link
- s106: an official link that carries another address in a short parameter (u=)
