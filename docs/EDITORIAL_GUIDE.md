# Editorial guide

The rules the checker enforces, written out, so a person or a language model can follow
them before the checker has to object. Independent guidance, not an official style
manual.

## Say what the number is a share of

Every share has a denominator, and the denominator is part of the meaning. A share of
investment financed by banks is not a share of firms holding a loan, even though both
are percentages and both come from the same survey. Name the population in the
sentence: *of surveyed firms*, *of investment*, *of applications*.

## Percentage points and percent are different measurements

Thirty-two percent against sixteen percent is sixteen percentage points, or twice the
share. It is not "sixteen percent higher"; that would be 18.6 against 16. Use
percentage points for a difference between two shares, and say *percent* only for a
relative change you have actually computed.

Use *percent* rather than the symbol in running text, and keep one convention through a
document.

## Compare like with like

One indicator, one population, one survey round per comparison. Different survey years
are not a time series unless the rounds are comparable and you say so. A city survey
does not describe a country. Formal, micro and informal surveys are separate products
with separate eligibility, and their estimates do not sit on one axis.

## Missing is not zero

A blank is an absence of measurement. Say which categories report no value, and do not
rank a set as if it were complete when it is not.

## Describe, do not explain

Survey estimates support description: levels, differences, rankings, changes between
observed rounds. They do not support causation without an identification strategy, and
they do not support significance without variance estimates. Write *reported*,
*differed*, *was higher*. Avoid *caused*, *led to*, *drove*, *because of*, *explains*.

## Write the finding into the headline

A headline naming the measure tells a reader nothing. A headline naming the result tells
them whether to read on. *Three indicators, 2025* is a label; *Access to bank credit
differs by 16 percentage points* is a finding.

## Prose rules for this project

- No em dashes. Use a comma, a colon, or a new sentence. This is a project preference,
  not anyone else's rule.
- No *not only X but Y*, no *it is not X, it is Y*, no *at the end of the day*, no *it
  is worth noting*.
- No emphasis without evidence. If something matters, say what it changes.
- Cut a sentence whose only job is to pre-empt an objection nobody made.
- One idea per paragraph, and let the paragraph run; a page of one-line paragraphs reads
  like a slide deck.

## Every figure carries its own record

Title states the finding. Subtitle states the population, the unit and the survey year.
Footnote states the source, the access date, anything excluded and why. A figure lifted
out of the article must still be readable on its own.

## Claims that can be opened

Wrap a load-bearing sentence in the brief:

    {{Sixteen percentage points separate the highest economy from the lowest.}}

It becomes a claim with an id, the figure and values behind it, the arithmetic, the
source, and the result of the automatic checks. Only a claim that passed a check is
marked verified. Anything the checker could not evaluate is marked for human review and
stays marked until a person signs it off.
