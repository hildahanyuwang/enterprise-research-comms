---
title: Inflation fell almost everywhere. Prices stayed above 2021 levels.
standfirst: Across the 174 economies with consumer price data for 2021, 2022 and 2024,
  inflation was lower in 2024 than in 2022 in 155 of them, and below 3 percent in 87.
  In none of the 174 were consumer prices back to where they stood in 2021.
kicker: Research note
byline: Hanyu Wang
byline_role: Research, Data and Communications
date: 13 December 2026
contact: https://hildahanyuwang.github.io/enterprise-research-comms/
layout: editorial
language: en
tags: Prices, Inflation, G20, World Development Indicators
methodology: Consumer price inflation and the consumer price index are taken from the
  World Bank's World Development Indicators, read through the public API on 13 December
  2026. The index, published on a 2010 base, is rebased here to 2021 so the comparison
  runs to the year before the episode; that is a division, not a new estimate, and both
  the published index and the rebased one are in the data file. An economy is counted
  only where all three years are present.
limitations: These are annual national consumer price indices compiled by statistical
  offices to their own national methods, and the basket differs between them. Inflation
  measured over a calendar year says nothing about where prices stood within it. No
  standard errors are published with these series, so no difference here is a test of
  significance.

audience: Policy and communications readers who follow macroeconomic data and have to
  explain it to non-specialists. The piece exists to separate a rate from a level,
  which is the distinction most often lost in coverage of this data.
source: World Bank, World Development Indicators (FP.CPI.TOTL.ZG, FP.CPI.TOTL), CC BY 4.0
access_date: 2026-12-13

dataset:
  file: data/wdi_prices_wide.csv

figures:
  - id: rates
    chart: dumbbell
    category: economy
    value: "inflation_2022,inflation_2024"
    filter:
      - "g20=yes"
      - "iso3!=ARG"
      - "iso3!=TUR"
    series_labels:
      inflation_2022: "2022"
      inflation_2024: "2024"
    unit: "%"
    decimals: 1
    sort: desc
    highlight: Japan
    title: Inflation fell in sixteen of these seventeen G20 economies
    subtitle: Annual consumer price inflation, percent, 2022 and 2024
    note:
      - Argentina and Turkiye are G20 members and are left out of this figure. Their
        2024 rates, 219.9 and 58.5 percent, are far outside the range of the rest and
        would compress every other economy into the left edge.

  - id: level
    chart: barh
    category: economy
    value: cumulative_price_rise_pct
    series_labels:
      cumulative_price_rise_pct: Change since 2021
    labels: all
    filter:
      - "g20=yes"
      - "iso3!=ARG"
      - "iso3!=TUR"
    unit: "%"
    decimals: 1
    sort: desc
    title: Consumer prices in 2024 stood above their 2021 level in every one of them
    subtitle: Change in the consumer price index between 2021 and 2024, percent,
      for the same seventeen G20 economies
    note:
      - "While the rate is above zero, a falling inflation rate means prices are
        rising more slowly rather than falling. Below zero they are falling, which
        happened in five of the 174 in 2024. In all 174 the 2024 price level was
        still above 2021."
      - Turkiye, left out of the rate figures for the same reason, is 320.2 percent
        above its 2021 level. Argentina publishes no index for both years, so no
        cumulative figure can be computed for it.

  - id: how_many
    chart: barh
    file: data/how_many.csv
    derivation: data/how_many.derivation.json
    category: statement
    value: economies
    decimals: 0
    labels: all
    sort: desc
    total: 174
    title: Out of 174 economies, the rate fell in 155; none ended 2024 below its
      2021 price level
    subtitle: Number of economies, of the 174 with consumer price data for 2021, 2022
      and 2024
    note:
      - "Each row counts a different thing. The first is a price level over three
        years, the other two a rate in a single year."

  - id: extremes
    chart: dumbbell
    category: economy
    value: "inflation_2022,inflation_2024"
    filter:
      - "iso3=ARG|TUR"
    series_labels:
      inflation_2022: "2022"
      inflation_2024: "2024"
    unit: "%"
    decimals: 1
    sort: desc
    title: The two G20 economies left out of the earlier figures, on their own scale
    subtitle: Argentina and Turkiye, annual consumer price inflation, percent,
      2022 and 2024
    note:
      - Shown separately because a shared axis with the other seventeen would compress
        them into a single band. The scale here is five times wider.

  - id: path
    chart: heatmap
    file: data/wdi_prices_long.csv
    category: economy
    series: year
    value: inflation_rate
    filter:
      - "g20=yes"
      - "iso3!=ARG"
      - "iso3!=TUR"
      - "year>=2021"
    unit: "%"
    decimals: 1
    sort: none
    title: The same four years, economy by economy
    subtitle: Annual consumer price inflation, percent, 2021 to 2024
    note:
      - Read across a row for one economy's path, and down a column to compare a year.
      - The colour scale runs across the whole grid, so a pale cell in 2021 and a pale
        cell in 2024 are the same rate.

products:
  - type: article
    figures: [rates, level, how_many, extremes]
  - type: newsletter
    file: newsletter.json
  - type: cards
    figure: level
    sizes: [link, square, portrait]
    kicker: Prices, 2021 to 2024
    title: Inflation fell almost everywhere. Prices stayed above 2021 levels.
    stats:
      - value: "155 of 174"
        label: economies where inflation was lower in 2024 than in 2022
      - value: "174 of 174"
        label: economies where consumer prices in 2024 still stood above their 2021 level
    cta: Read the research note
  - type: carousel
    file: carousel.json
    mode: light
    size: portrait
  - type: infographic
    file: infographic.json
  - type: story
    file: story.json
  - type: preview
    file: social.json
  - type: slides
    figures: [how_many, rates, level]
  - type: page
---

Inflation is a rate. The price level is a stock. Coverage of the past three years has
mostly reported the first and left readers to infer the second, and the inference runs
the wrong way: a falling rate is often read as prices coming back down.

The World Bank's World Development Indicators now carry consumer price data for
2021, 2022 and 2024 in 174 economies, which is what this piece counts. They give
a plain answer.
{{fell@how_many: Inflation was lower in 2024 than in 2022 in 155 of those 174 economies, and
below 3 percent in 87 of them.}} On the second question the answer has no exceptions.
{{level@how_many: In all 174, consumer prices in 2024 stood above their 2021 level.}}

[figure:how_many]

The G20 shows the shape of it without the extremes. Among its seventeen members whose
rates stay inside a readable range, inflation fell between 2022 and 2024 in sixteen,
and rose in one.

[figure:rates]

That is the disinflation most people have in mind. Japan is the exception, and a small
one. Ten of the seventeen were below 3 percent in 2024, and a group spread between 2.0
and 13.7 percent in 2022 had closed to between 0.2 and 8.4 percent.

## What a falling rate did not do

Set the same seventeen economies against their own 2021 prices and the picture inverts.

[figure:level]

{{spread@level: Consumer prices in 2024 ranged from 2.4 percent above their 2021 level in
China to 30.6 percent above in Russia.}} Not one is below. For a household, the second
figure is the one that describes the last three years: the shopping that cost 100 in
2021 cost between 102 and 131 in 2024, and a falling rate only means that number
stops climbing quickly.

The two readings are not in conflict, and neither is wrong. They answer different
questions. A central bank's target is the rate, and the rate has come down. A
reader asking whether things are back to normal is asking about the level, and the
level says no.

## Where the extremes went

Argentina and Turkiye are left out of both figures, and the reason is worth stating
rather than hiding in a note. On a shared axis the other seventeen collapse into a
single band, and a figure that cannot be read is not a more complete figure. They get
their own scale instead.

[figure:extremes]

On the level, Turkiye's consumer price index in 2024 stood at 420.2 against a 2021 base
of 100, which is the same statement as every row of [fig:level] and an order of
magnitude larger. Argentina publishes no index for both of the years needed, so
no cumulative comparison can be made for it at all: its rate is available and its level is not.

## Reading this data

Three things to settle before quoting any of it. The indices are national, built by
national statistical offices to their own methods and their own baskets, so a
comparison across economies is a comparison of national measurements rather than of one
measurement applied twice. The figures are annual, which hides everything that happened
inside a year. And the rebasing to 2021 is a choice of starting point: 2021 is the year
before the episode, which makes it the useful comparison, but it is not a neutral one.

The series, the exact API calls and the date they were read are in the data folder
beside this piece.
