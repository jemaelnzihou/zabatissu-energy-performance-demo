"""ZABATISSU energy calculations. No network, telemetry or persistent data writes."""
import csv
import io
import math
import re
from html import escape

import pandas as pd

REQUIRED = ['timestamp', 'interval_hours', 'facility_kwh', 'it_kwh']
ISO = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})$')
MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100000


def load_csv(raw):
    if isinstance(raw, str):
        raw = raw.encode('utf-8')
    if len(raw) > MAX_BYTES:
        raise ValueError('Maximum file size is 20 MB.')
    try:
        text = raw.decode('utf-8-sig')
        rows = csv.reader(io.StringIO(text), strict=True)
        header = next(rows)
        header = [v.strip() for v in header]
        if len(set(header)) != len(header):
            raise ValueError('Duplicate column names are not allowed.')
        if not set(REQUIRED).issubset(header):
            raise ValueError('Required columns: ' + ', '.join(REQUIRED))
        records = []
        for line, row in enumerate(rows, start=2):
            if not row or all(not v.strip() for v in row):
                continue
            if len(row) != len(header):
                raise ValueError(f'CSV row {line}: column count does not match header.')
            records.append(dict(zip(header, [v.strip() for v in row])))
            if len(records) > MAX_ROWS:
                raise ValueError('Maximum row count is 100,000.')
    except (UnicodeError, csv.Error, StopIteration) as exc:
        raise ValueError('Use a valid UTF-8 comma-delimited CSV with a header and data.') from exc
    if not records:
        raise ValueError('CSV contains no data rows.')
    data = pd.DataFrame(records)[REQUIRED].copy()
    valid_time = data.timestamp.map(lambda x: bool(ISO.fullmatch(x)))
    if not valid_time.all():
        raise ValueError('Use ISO interval-start timestamps with Z or an explicit UTC offset.')
    try:
        data['timestamp'] = pd.to_datetime(data.timestamp, utc=True, format='mixed', errors='raise')
        for c in REQUIRED[1:]:
            data[c] = pd.to_numeric(data[c], errors='raise').astype(float)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError('Invalid calendar date or numeric value. No rows were imported.') from exc
    if not data[REQUIRED[1:]].map(math.isfinite).all().all():
        raise ValueError('Numeric values must be finite and nonmissing.')
    if not ((data.interval_hours > 0) & (data.interval_hours <= 24)).all():
        raise ValueError('interval_hours must be greater than 0 and at most 24.')
    if not ((data.it_kwh > 0) & (data.facility_kwh >= data.it_kwh)).all():
        raise ValueError('Require IT energy > 0 and facility energy ≥ IT energy on every interval.')
    if data.timestamp.duplicated().any():
        raise ValueError('Duplicate interval-start timestamps are not allowed.')
    data = data.sort_values('timestamp').reset_index(drop=True)
    durations = pd.to_timedelta(data.interval_hours, unit='h')
    if (durations <= pd.Timedelta(0)).any():
        raise ValueError('Interval duration is below the supported timestamp precision.')
    if not all(math.isfinite(float(data[c].sum())) for c in ['facility_kwh', 'it_kwh', 'interval_hours']):
        raise ValueError('Aggregate energy or duration exceeds supported numeric range.')
    ends = data.timestamp + durations
    if len(data) > 1 and (data.timestamp.iloc[1:].reset_index(drop=True) < ends.iloc[:-1].reset_index(drop=True)).any():
        raise ValueError('Overlapping intervals are not allowed.')
    data['infrastructure_kwh'] = data.facility_kwh - data.it_kwh
    data['pue'] = data.facility_kwh / data.it_kwh
    return data


def calculate(data, rate=0.10, reduction=10.0, threshold=1.30, capex=0.0):
    if not all(math.isfinite(v) for v in [rate, reduction, threshold, capex]):
        raise ValueError('Assumptions must be finite.')
    if rate < 0 or not 0 <= reduction <= 100 or threshold < 1 or capex < 0:
        raise ValueError('Use nonnegative rate/cost, reduction 0–100%, and threshold ≥1.')
    facility = float(data.facility_kwh.sum())
    it = float(data.it_kwh.sum())
    hours = float(data.interval_hours.sum())
    end = data.timestamp.iloc[-1] + pd.to_timedelta(data.interval_hours.iloc[-1], unit='h')
    span = (end - data.timestamp.iloc[0]).total_seconds() / 3600
    infra = facility - it
    saved = infra * reduction / 100
    annual = saved / hours * 8760
    annual_cost = annual * rate
    gaps = max(0.0, span - hours)
    return dict(facility_kwh=facility, it_kwh=it, infrastructure_kwh=infra, pue=facility/it,
                infrastructure_share=100*infra/facility, hours=hours, span_hours=span,
                gap_hours=gaps, coverage=100*hours/span, energy_charge=facility*rate,
                rate=rate, reduction=reduction, threshold=threshold, saved_kwh=saved,
                period_savings=saved*rate, annualized_savings=annual_cost,
                scenario_pue=(facility-saved)/it, capex=capex,
                simple_payback_years=capex/annual_cost if annual_cost > 0 and capex > 0 else None,
                flagged=int((data.pue > threshold).sum()), start=str(data.timestamp.iloc[0]), end=str(end))


def daily_totals(data):
    # Allocate cross-midnight intervals proportionally; this assumes uniform within-interval energy use.
    parts = []
    for row in data.itertuples():
        start = row.timestamp
        end = start + pd.to_timedelta(row.interval_hours, unit='h')
        while start < end:
            stop = min(end, start.normalize() + pd.Timedelta(days=1))
            fraction = (stop-start).total_seconds()/(row.interval_hours*3600)
            parts.append((start.normalize(), row.facility_kwh*fraction, row.it_kwh*fraction))
            start = stop
    result = pd.DataFrame(parts, columns=['date', 'facility_kwh', 'it_kwh']).groupby('date').sum()
    result['infrastructure_kwh'] = result.facility_kwh - result.it_kwh
    result['pue'] = result.facility_kwh/result.it_kwh
    return result


def report_html(metrics, source, boundary, mode, notes):
    m = metrics
    rows = ''.join(f'<tr><td>{escape(k.replace("_", " "))}</td><td>{escape(str(v))}</td></tr>' for k,v in m.items())
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>ZABATISSU Energy Review</title>
<style>body{{font:16px Arial;max-width:950px;margin:40px auto;padding:25px;color:#13283c}}h1{{color:#13283c}}table{{border-collapse:collapse;width:100%}}td{{padding:9px;border-bottom:1px solid #ccd4dc}}.tag{{background:#fff0c7;padding:12px}}p{{line-height:1.5}}</style>
<h1>ZABATISSU Energy Performance Review</h1><p class="tag">{escape(mode)}</p>
<p><b>Dataset:</b> {escape(source)}<br><b>Meter boundary (user declaration):</b> {escape(boundary)}</p>
<table>{rows}</table><h2>Observations supplied by the user</h2><p>{escape(notes).replace(chr(10), '<br>')}</p>
<h2>Method and limits</h2><p>Period PUE = total facility energy ÷ total IT energy. Infrastructure = facility − IT. Costs use a flat USD/kWh rate and exclude demand charges, taxes and time-of-use effects. Scenario reductions assume fixed IT energy. Annualized scenarios extrapolate observed energy per hour to 8,760 hours without weather or workload normalization. Simple payback excludes operating costs, maintenance, financing and discounting. No verified savings, engineering certification or compliance determination is implied. Input calibration and boundary completeness require independent verification.</p><p>Generated with ZABATISSU Energy Performance Toolkit v2.0. Save/print this HTML to PDF using your browser.</p></html>'''
