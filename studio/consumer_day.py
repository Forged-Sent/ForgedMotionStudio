"""Project only the prescribed exercise rows around one private session."""

from html import escape
import json
from pathlib import Path

from squat_portable import digest, encoded, fields, require


SCHEMA = 'fms-consumer-day-host/1'
MAX_DAY = 16 * 1024


def project(reader, saved, workouts):
    """Names and weight modes come from the reopened cache, never the browser."""
    row = saved['row']
    require(digest(workouts) == row['workouts_sha256'], 'Wrong workout revision')
    entry = json.loads(workouts)[row['day'] - 1]
    fields(entry, day=row['day'])
    exercises = reader.day_rows(row)
    for item, (movement, text) in zip(exercises, entry['exercises'], strict=True):
        fields(item, movementId=movement)
        item['prescription'] = text
    return checked(dict(week=entry['week'], minutes=entry['minutes'], sessionType=entry['sessionType'],
                        exercises=exercises), saved)


def checked(day, saved, reader=None):
    """A pinned text snapshot survives withdrawal but cannot grant another film."""
    row = saved['row']
    require(isinstance(day, dict) and day.keys() == {'week', 'minutes', 'sessionType', 'exercises'}
            and len(encoded(day)) <= MAX_DAY
            and type(day['week']) is int and day['week'] > 0
            and type(day['minutes']) is int and day['minutes'] >= 0
            and day['sessionType'] in ('Core', 'Recovery', 'Optional')
            and isinstance(day['exercises'], list) and row['position'] < len(day['exercises']),
            'Incomplete workout day')
    for item in day['exercises']:
        require(isinstance(item, dict)
                and item.keys() == {'movementId', 'displayName', 'weightMode', 'prescription'}
                and item['weightMode'] in ('required', 'optional', 'none')
                and all(isinstance(v, str) and v.strip() for v in item.values()),
                'Unexpected workout text or fields')
    fields(day['exercises'][row['position']], movementId=row['movementId'], displayName=saved['displayName'],
           weightMode=saved['weightMode'], prescription=saved['prescription'])
    if reader is not None:
        # Check even the text-only neighbors against the registration on each
        # resume. Prescriptions stay bound by the separately retained host pin.
        for item, binding in zip(day['exercises'], reader.day_rows(row), strict=True):
            fields(item, **binding)
    return day


def layout(day, saved, panel, refusal):
    """Render the text first. A denied host gets no player or preview control."""
    checked(day, saved)
    row = saved['row']
    selected = row['position']
    rows = []
    for i, item in enumerate(day['exercises']):
        name = escape(item['displayName'])
        action = ''
        if i == selected:
            if not refusal:
                action = ('<button type="button" id="showFilm" aria-haspopup="dialog" '
                          'aria-controls="viewer" hidden><svg width="16" height="16" viewBox="0 0 16 16" '
                          'fill="currentColor" aria-hidden="true"><path d="M3 1l11 7-11 7z"/></svg>'
                          'Preview film</button>')
            action += f'<p id="availability" tabindex="-1" role="status">{escape(refusal or "")}</p>'
        rows.append(f"""<li>
  <span class="ordinal" aria-hidden="true">{i+1:02}</span>
  <div class="exercise"><h2>{name}</h2><p>{escape(item['prescription'])}</p></div>
  <div class="tools">{action}<details class="draft">
    <summary aria-label="Set note for exercise {i+1}, {name}">Set note</summary>
    <textarea id="set-{i}" rows="2" maxlength="500" autocomplete="off" spellcheck="false"
      aria-label="Exercise {i+1}, {name}" placeholder="Enter reps or a note"></textarea>
  </details></div>
</li>""")
    label = 'Private · Text only' if refusal else 'Private technical preview'
    duration = f" · {day['minutes']} min" if day['minutes'] else ''
    overview = f"""<main id="workout">
  <div class="row"><span class="tag">Week {day['week']} · {day['sessionType']}{duration}</span>
    <span class="badge" id="dayBadge">{label}</span></div>
  <h1>Day {row['day']}</h1>
  <p class="summary">{escape(row['equipment'])} · {len(rows)} exercises</p>
  <p class="privacy">Set notes stay on this page. Reloading clears them.</p>
  <ol role="list">{''.join(rows)}</ol>
  <p class="privacy">For private review only. Movement, appearance and release are unapproved.</p>
</main>"""
    if not refusal:
        overview += ('<dialog id="viewer" aria-label="' + escape(saved['displayName']) +
                     ' preview"><div id="viewerBar"><button id="back" autofocus>‹ Back to workout</button>'
                     f'<small>Exercise {selected+1} of {len(rows)}</small></div>' + panel + '</dialog>')
    return overview, Path(__file__).with_name('consumer_day.css').read_text(encoding='utf-8')
