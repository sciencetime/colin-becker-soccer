#!/usr/bin/env python3
"""Build the portfolio's static pages from its player data and templates."""

import argparse
import calendar
from datetime import date
from html import escape
import json
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / '_templates'


def html(value):
    return escape(str(value), quote=True)


def template(name, values):
    return Template((TEMPLATES / name).read_text(encoding='utf-8')).substitute(values)


def cells(items):
    return ''.join(f'<td>{html(item)}</td>' for item in items)


def rows(records):
    return '\n'.join(
        f'              <tr><th scope="row">{html(label)}</th>{cells(values)}</tr>'
        for label, *values in records
    )


def metrics(items):
    return ''.join(
        f'<div class="metric"><dt>{html(label)}</dt><dd>{html(value)}</dd></div>'
        for label, value in items
    )


def rate(numerator, denominator, decimals, *, percent=False):
    if not denominator:
        return '—'
    value = numerator / denominator
    if percent:
        return f'{value:.{decimals}%}'.removesuffix('%').rstrip('0').rstrip('.') + '%'
    return f'{value:.{decimals}f}'


def ordinal(place):
    suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(place % 10, 'th')
    if 11 <= place % 100 <= 13:
        suffix = 'th'
    return f'{place}{suffix}'


def display_date(value, *, include_year=False):
    parts = value.split('-')
    day = date.fromisoformat(value if len(parts) == 3 else value + '-01')
    label = calendar.month_abbr[day.month]
    if len(parts) == 2:
        return f'{label} {day.year}'
    return f'{label} {day.day}, {day.year}' if include_year else f'{label} {day.day}'


def season_totals(record):
    goals, assists = record['goals'], record['assists']
    return {
        'Appearances': record['appearances'],
        'Starts': record['starts'],
        'Goals': goals,
        'Assists': assists,
        'Points': 2 * goals + assists,
        'Shots': record['shots'],
        'Shot conversion': rate(goals, record['shots'], 1, percent=True),
        'Game-winning goals': record['game_winning_goals'],
        'Goal contributions': goals + assists,
    }


def validate_season(season):
    splits = season['team_stats']
    for key, overall in splits['overall'].items():
        if not 0 <= splits['conference'][key] <= overall:
            raise ValueError(f"{season['year']}: invalid conference or overall {key}")
    for split in splits.values():
        if split['starts'] > split['appearances']:
            raise ValueError(f"{season['year']}: starts exceed appearances")
    if season['match_log_complete']:
        logged = {
            'appearances': len(season['matches']),
            'goals': sum(match['goals'] for match in season['matches']),
            'assists': sum(match['assists'] for match in season['matches']),
        }
        if any(splits['overall'][key] != value for key, value in logged.items()):
            raise ValueError(f"{season['year']}: complete match log disagrees with overall totals")


def national_sections(report, overall, team_short):
    if report is None:
        return '', '', '', ''
    org, division = report['organization'], report['division']
    appearances = report['appearances']
    shots, on_goal, assists = report['shots'], report['shots_on_goal'], report['assists']
    rank = report.get('assists_rank')
    rank_label = ''
    if rank:
        rank_label = ('Tied ' if rank['tied'] else '') + ordinal(rank['place'])
    scope = (
        f"{org} national reporting used {appearances} appearances, "
        f"while {team_short} official season totals cover {overall['Appearances']} appearances."
    )
    values = {
        'report_title': f'{org} {division}', 'report_org': org, 'report_url': report['url'],
        'report_scope': scope, 'national_assists': assists, 'national_shots': shots,
        'national_shots_on_goal': on_goal,
        'assist_rank_note': f'{rank_label} nationally by total' if rank_label else '',
        'shots_note': 'Appears on published leaderboard' if report['shots_listed'] else '',
        'shots_on_goal_note': 'Appears on published leaderboard' if report['shots_on_goal_listed'] else '',
    }
    section = template('national.partial', {key: html(value) for key, value in values.items()} | {
        'national_metrics': metrics([
            ('Assists per game', rate(assists, appearances, 3)),
            ('Shots per game', rate(shots, appearances, 2)),
            ('Shots on goal per game', rate(on_goal, appearances, 2)),
            ('Shooting accuracy', rate(on_goal, shots, 1, percent=True)),
        ])
    })
    card = ''
    if rank_label:
        card = (
            '        <a class="rank panel" href="statistics.html#national">'
            f'<strong>{html(rank_label)}</strong><span>Nationally in total assists<br>'
            f'<small>{html(org)} {html(division)}</small></span></a>\n'
        )
    return section, card, f', {org} national reporting', ', national assists ranking' if card else ''


def video_cell(match):
    video = match.get('video', {})
    if 'url' in video:
        label = f"Watch Match: {match['opponent']}, {display_date(match['date'], include_year=True)} ({video['platform']})"
        return f'<a class="text-link" href="{html(video["url"])}" aria-label="{html(label)}">Watch Match</a>'
    return 'Not streamed' if video.get('status') == 'not_streamed' else 'No footage link supplied'


def match_rows(matches, *, film_year=None):
    records = []
    for match in matches:
        scored, conceded = match['team_goals'], match['opponent_goals']
        result = 'W' if scored > conceded else 'L' if scored < conceded else 'T'
        day = display_date(match['date'])
        label = day if film_year is None else film_year
        values = [match['opponent'], f'{result} {scored}–{conceded}', match['goals'], match['assists']]
        if film_year is not None:
            values.insert(0, day)
            values.append(match.get('video', {}).get('platform', '—'))
        records.append(
            f'              <tr><th scope="row">{html(label)}</th>{cells(values)}'
            f'<td>{video_cell(match)}</td></tr>'
        )
    return '\n'.join(records)


def games_display(record):
    games = str(record['games'])
    if 'substitute_games' in record:
        games += f" ({record['substitute_games']})"
    return games


def historical_table(title, records, teams):
    return template('historical.partial', {
        'historical_title': html(title),
        'historical_rows': rows(
            (record['season'], teams[record['team']]['name'], '/'.join(record['positions']),
             games_display(record), record['goals'], record['assists'])
            for record in records
        ),
    })


def select_options(values):
    return ''.join(f'<option value="{html(value)}">{html(value)}</option>' for value in values)


def playing_history(data, clubs):
    entries = []
    for entry in data['playing_history']:
        name = data['teams'][entry['team']]['name']
        detail = ''
        if 'start_year' in entry:
            end = entry['end_year'] if entry['end_year'] is not None else 'present'
            detail = f"{entry['start_year']}–{end}"
        if 'club_season' in entry:
            season = clubs[(entry['team'], entry['club_season'])]
            detail = (
                f"{season['season']} · {games_display(season)} games, "
                f"{season['goals']} goals, {season['assists']} assists"
            )
        span = f'<span>{html(detail)}</span>' if detail else ''
        entries.append(f'          <li><strong>{html(name)}</strong>{span}</li>')
    return '\n'.join(entries)


def timeline(milestones, honors):
    entries = []
    for milestone in milestones:
        when = milestone['date']
        title = honors[milestone['honor']]['title'] if 'honor' in milestone else milestone['title']
        entries.append(
            f'          <li><time datetime="{html(when)}">{display_date(when, include_year=True)}</time>'
            f'<strong>{html(title)}</strong></li>'
        )
    return '\n'.join(entries)


def career_range(stage):
    end = stage['end'] if stage['end'] is not None else 'present'
    return f"{stage['start']}–{end}"


def career_photos(photos, stage):
    records = [photo for photo in photos.values() if photo.get('stage') == stage]
    records.sort(key=lambda photo: not photo.get('featured', False))
    figures = []
    for photo in records:
        sizes = photo['sizes']
        source = sizes[-1]
        srcset = ', '.join(f"assets/images/{size['file']} {size['width']}w" for size in sizes)
        featured = photo.get('featured', False)
        css_class = 'career-photo career-photo-feature' if featured else 'career-photo'
        sizes_hint = '(max-width: 37rem) 90vw, 38vw' if featured else '(max-width: 37rem) 45vw, 22vw'
        figures.append(
            f'            <figure class="{css_class}">'
            f'<img src="assets/images/{html(source["file"])}" srcset="{html(srcset)}" sizes="{sizes_hint}" '
            f'width="{source["width"]}" height="{source["height"]}" alt="{html(photo["alt"])}" '
            'loading="lazy" decoding="async"></figure>'
        )
    return '\n'.join(figures)


def highlight_cards(records):
    cards = []
    for record in records:
        video_id = record['video_id']
        values = {
            'highlight_title': record['title'], 'highlight_event': record['event'],
            'highlight_period': record['period'], 'highlight_url': record['url'],
            'highlight_thumbnail': f'https://i.ytimg.com/vi/{video_id}/hqdefault.jpg',
            'highlight_embed': f'https://www.youtube.com/embed/{video_id}',
        }
        partial = 'highlight.partial' if record.get('embeddable') else 'highlight-link.partial'
        cards.append(template(partial, {key: html(value) for key, value in values.items()}).rstrip())
    return '\n'.join(cards)


def render(data):
    identity, teams, academics = data['identity'], data['teams'], data['academics']
    seasons = {season['year']: season for season in data['collegiate_seasons']}
    if len(seasons) != len(data['collegiate_seasons']):
        raise ValueError('Collegiate season years must be unique')
    for record in seasons.values():
        validate_season(record)
    season = seasons[data['featured_collegiate_season']]
    year, team = season['year'], teams[season['team']]
    team_short = team.get('short_name', team['name'])
    position, *other_positions = season['positions']
    first, last = identity['first_name'], identity['last_name']
    full_name = f'{first} {last}'
    style = f"{identity['dominant_foot']}-footed"
    role = 'Right Winger' if position == 'Right Wing' else position
    bio = f"{full_name} is a {style.lower()} {'winger' if position.endswith(' Wing') else position.lower()} from {identity['hometown']}. "
    if other_positions:
        positions = ', '.join(season['positions'][:-1]) + ' and ' + other_positions[-1]
        bio += f'He played at {positions.lower()} during his {year} collegiate season.'
    else:
        bio += f'He played exclusively at {position.lower()} during his {year} collegiate season.'
    prior = [value.lower() for value in identity['previous_positions']]
    if prior:
        positions = ', '.join(prior[:-1]) + ' and ' + prior[-1] if len(prior) > 1 else prior[0]
        bio += f' His previous positions include {positions}.'

    honors, milestones = data['honors'], data['milestones']
    photo = data['photography']
    award = honors[photo['all-region']['honor']]
    night = seasons[photo['night-action']['season']]
    gameday = seasons[photo['gameday']['season']]
    overall = season_totals(season['team_stats']['overall'])
    conference = season_totals(season['team_stats']['conference'])
    games, starts = overall['Appearances'], overall['Starts']
    national, rank_card, national_meta, ranking_meta = national_sections(season.get('national_reporting'), overall, team_short)
    honor_card = ''
    if season.get('featured_honor'):
        honor = honors[season['featured_honor']]
        milestone = next((item for item in milestones if item.get('id') == season.get('featured_milestone') and 'id' in item), None)
        detail = f"<span>{html(milestone['dashboard_label'])}</span>" if milestone else ''
        honor_card = (
            '        <a class="panel honor" href="achievements.html">'
            f'<span class="eyebrow">{honor["year"]} collegiate honor</span>'
            f'<strong>{html(honor["title"])}</strong>{detail}</a>\n'
        )

    college, school = academics['college'], academics['high_school']
    weighted, unweighted = school['weighted_gpa'], school['unweighted_gpa']
    progression = data['career_progression']
    club_path = ' · '.join(teams[record['team']]['name'] for record in reversed(data['club_seasons']))
    collegiate_path = ' · '.join(dict.fromkeys(
        teams[record['team']].get('display_name', teams[record['team']]['name'])
        for record in sorted(seasons.values(), key=lambda item: item['year'])
    ))
    values = {
        'club_range': career_range(progression['club']),
        'high_school_range': career_range(progression['high_school']),
        'collegiate_range': career_range(progression['collegiate']),
        'club_path': club_path, 'collegiate_path': collegiate_path,
        'first_name': first, 'last_name': last, 'full_name': full_name,
        'first_upper': first.upper(), 'last_upper': last.upper(),
        'year': year, 'team_name': team['name'], 'team_short': team_short,
        'team_display': team.get('display_name', team['name']),
        'position': position, 'position_lower': position.lower(), 'role': f'{style.title()} {role}',
        'class_lower': season['class_year'].lower(), 'jersey': season['jersey'],
        'player_profile_url': season['player_profile_url'], 'player_bio': bio,
        'night_uniform': photo['night-action']['uniform'], 'night_jersey': night['jersey'],
        'gameday_team': teams[gameday['team']].get('short_name', teams[gameday['team']]['name']),
        'gameday_jersey': gameday['jersey'], 'action_uniform': photo['red-action']['uniform'],
        'college_name': teams[college['school']]['name'], 'major': college['major'],
        'college_gpa': college['gpa'] if college['gpa'] is not None else 'pending',
        'high_school_name': teams[school['school']]['name'],
        'weighted_gpa': f"{weighted['value']} / {weighted['scale']}",
        'unweighted_gpa': f"{unweighted['value']} / {unweighted['scale']}", 'sat': school['sat'],
        'award_year': award['year'], 'award_title': award['title'], 'award_photo_title': award['title'],
        'award_team': teams[award['team']].get('display_name', teams[award['team']]['name']),
        'milestone_year': max(item['date'][:4] for item in milestones),
        'national_meta': national_meta, 'ranking_meta': ranking_meta,
        'starts_note': (
            f'{first} started all {games} matches.' if games and starts == games
            else f'{first} started {starts} of {games} matches.'
        ),
    }
    clubs = {(club['team'], club['season']): club for club in data['club_seasons']}
    career = [
        (record['year'], teams[record['team']]['name'], *(record['team_stats']['overall'][key] for key in ('appearances', 'goals', 'assists')))
        for record in sorted(seasons.values(), key=lambda entry: entry['year'], reverse=True)
    ]
    school_honors = []
    for honor in honors.values():
        if honor['level'] == 'high_school':
            vote = f"<span>Voted on by the {html(honor['voted_by'].lower())}</span>" if honor.get('voted_by') else ''
            school_honors.append(
                f"            <li><strong>{html(honor['season'])} · {html(honor['title'])}</strong>{vote}</li>"
            )

    film_seasons = [record for record in sorted(seasons.values(), key=lambda item: item['year'], reverse=True) if record['matches']]
    film_opponents = sorted({match['opponent'] for record in film_seasons for match in record['matches']})

    feet, inches = divmod(identity['height_inches'], 12)
    return {key: html(value) for key, value in values.items()} | {
        'home_metrics': metrics((key, overall[key]) for key in ('Appearances', 'Starts', 'Goals', 'Assists', 'Goal contributions')),
        'home_highlights': f'      <div class="highlights">\n{rank_card}{honor_card}      </div>\n' if rank_card or honor_card else '',
        'profile_metrics': metrics([
            ('Primary position', position), ('Dominant foot', identity['dominant_foot']),
            ('Height', f'{feet}′{inches}″'), ('Weight', f"{identity['weight_lbs']} lbs"),
            ('Jersey', f"#{season['jersey']}"), ('Hometown', identity['hometown']),
        ]),
        'playing_history': playing_history(data, clubs),
        'club_photos': career_photos(photo, 'club'),
        'high_school_photos': career_photos(photo, 'high_school'),
        'club_highlights': highlight_cards(data['historical_highlights']),
        'derived_metrics': metrics([
            ('Starting percentage', rate(starts, games, 1, percent=True)),
            ('Contributions / appearance', rate(overall['Goal contributions'], games, 2)),
            ('Assists / appearance', rate(overall['Assists'], games, 2)),
            ('Shots / appearance', rate(overall['Shots'], games, 2)),
            ('Conference contributions / appearance', rate(conference['Goal contributions'], conference['Appearances'], 2)),
        ]),
        'season_rows': rows((key, value, conference[key]) for key, value in overall.items()),
        'national_nav': '<a href="#national">National</a>' if national else '',
        'national_section': national,
        'match_rows': match_rows(season['matches']),
        'career_rows': rows(career),
        'historical_tables': (
            historical_table('Club seasons', data['club_seasons'], teams)
            + historical_table('High school seasons', data['high_school_seasons'], teams)
        ).rstrip(),
        'film_seasons': select_options(record['year'] for record in film_seasons),
        'film_opponents': select_options(film_opponents),
        'film_rows': '\n'.join(match_rows(record['matches'], film_year=record['year']) for record in film_seasons),
        'high_school_honors': '\n'.join(school_honors),
        'milestones': timeline(milestones, honors),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if committed HTML needs regeneration')
    args = parser.parse_args()
    data = json.loads((ROOT / 'data' / 'player.json').read_text(encoding='utf-8'))
    values = render(data)
    pages = {path.name: template(path.name, values) for path in sorted(TEMPLATES.glob('*.html'))}
    stale = []
    for name, page in pages.items():
        output = ROOT / name
        expected = page.encode('utf-8')
        if args.check:
            if not output.exists() or output.read_bytes() != expected:
                stale.append(name)
        else:
            output.write_bytes(expected)
    if stale:
        parser.exit(1, 'Regenerate stale pages: ' + ', '.join(stale) + '\n')


if __name__ == '__main__':
    main()
