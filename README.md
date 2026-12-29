# dsk-usage

Minimal non-interactive CLI for DeepSeek API spend and peak-hour pricing.

```text
$ dsk-usage
today ~$0.0042
off-peak (01-03; 07-22), peak in 10h 46m
balance $12.34
```

## Install

Requires [uv](https://docs.astral.sh/uv/).

```sh
cd ~/Proyectos/dsk-usage
uv tool install .
```

## API key

Create a key at <https://platform.deepseek.com/api_keys> and save it (single line) in:

```text
~/.config/dsk-usage/api_key
```

With permissions locked down:

```sh
mkdir -p ~/.config/dsk-usage
printf '%s\n' 'sk-...' > ~/.config/dsk-usage/api_key
chmod 600 ~/.config/dsk-usage/api_key
```

`DEEPSEEK_API_KEY` overrides the file if set. `$XDG_CONFIG_HOME` is respected.

## How `today` is calculated

DeepSeek has no public usage endpoint. The CLI only calls the official balance endpoint
`GET https://api.deepseek.com/user/balance` with the API key; checking it is free and never
calls a model.

The balance at the first run of each local day becomes the baseline, and the balance drops
observed on later runs are added up. Balance increases (top-ups) are ignored. Usage before the
first run of the day is not counted. State lives in `~/.local/state/dsk-usage/state.json`
(`$XDG_STATE_HOME` is respected). Balance precision also limits precision of the daily figure.
The `~` in the `today` line marks it as an approximation.

If both USD and CNY balances are returned, USD is used.

## Peak hours

Official schedule: peak rates apply **Monday to Friday, 01:00–04:00 and 06:00–10:00 UTC**,
excluding Chinese public holidays. Everything else, including full weekends and Chinese public
holidays, is off-peak at half price.

The CLI computes this from UTC, so local timezone and daylight-saving changes need no
configuration. It prints the peak status with today's local off-peak periods in 24-hour format,
for example `off-peak (01-03; 07-22), peak in 10h 46m` or
`peak, off-peak (01-03; 07-22) in 3h`. Whole hours omit `:00`; half-hour offsets keep minutes.
On weekends and Chinese public holidays the range is `(00-24)`.

Weekday Chinese public holidays for 2026–2027 from the State Council schedules are embedded in
`src/dsk_usage/peak.py`; update that set when the next year's schedule is published. Weekend
make-up workdays stay off-peak because peak is defined as Monday–Friday UTC.

## Development

```sh
uv run dsk-usage
uv run python -m unittest discover -s tests
```
