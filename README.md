# Colin Becker Soccer

Static player portfolio hosted on [GitHub Pages](https://sciencetime.github.io/colin-becker-soccer/).

## Update player data

1. Edit [data/player.json](data/player.json). Keep the official college totals and national reporting in their respective sections.
2. From the repository root, run `python3 scripts/build.py` with Python 3.9 or newer.
3. Review the generated page diffs and run `python3 scripts/build.py --check`. The check exits with an error if the committed HTML needs regeneration.
4. Commit the JSON and regenerated HTML together. GitHub Pages publishes the committed root HTML from `main`.

The generator uses the Python standard library. The site serves complete HTML with metadata, navigation and tables even if JavaScript is disabled. The match filter is a browser-side enhancement. GitHub Pages serves the generated HTML and does not run the generator, so a data-only commit will leave the public pages unchanged. Edit `_templates/` for intentional markup or copy changes. The root HTML files are generated.

## Data structure

| Key | What to edit |
| --- | --- |
| `identity` | Name, hometown, dominant foot, height in inches, weight in pounds and previous positions. |
| `teams` | Team and school names indexed by stable IDs. Optional short and display names control wording in the UI. |
| `academics` | College and high school records reference a team/school ID. Use `null` for a pending college GPA. |
| `playing_history`, `club_seasons` | History entries reference team IDs and can point to a club season by its label. Club seasons hold appearances, goals and assists. Use `null` if club appearances are unknown. |
| `collegiate_seasons` | One record per calendar year, with team ID, class year, jersey number, ordered positions (primary first), official profile URL, team totals and match log. A single position means it was played exclusively that season. |
| `featured_collegiate_season` | Year used for the homepage, profile and detailed Statistics view. Additional collegiate seasons appear in the career table automatically. The site has a single featured season view. |
| `collegiate_seasons[].team_stats` | Official team totals split into `overall` and `conference`. Record appearances, starts, goals, assists, shots and game-winning goals. |
| `collegiate_seasons[].matches` | One row per appearance, in display order. Use ISO dates (`YYYY-MM-DD`), opponent, team and opponent scores, and the player's goals and assists. Set `match_log_complete` to `true` when the log covers every appearance. The generator then checks appearances, goals and assists against the official overall totals. |
| `collegiate_seasons[].national_reporting` | Separate report with organization, division, source URL, appearances, assists, shots, shots on goal, leaderboard flags and optional assist rank. Use `null` when a season has no national report. |
| `honors`, `milestones` | Honors have stable IDs, years, levels and team IDs. Milestones are listed in timeline order and use a full ISO date or `YYYY-MM` when only the month is known. A milestone can reference an honor instead of repeating its title. A season can optionally reference a featured honor and milestone for the homepage. |
| `photography` | References to the seasons and honor depicted in the existing photos, plus kit information for alt text. Keep these references tied to the photographs when changing the featured season. |

The generator calculates points (two per goal and one per assist), goal contributions (goals plus assists), starting percentage, shot conversion, rates per appearance and national shooting accuracy. Overall rates use overall appearances, conference rates use conference appearances, and national rates use the appearances in the national report. A zero denominator displays as an em dash.

To add a collegiate season, append a new record with a unique year. Set `featured_collegiate_season` to that year when it should drive the overview and detailed statistics. Keep prior records in the array for the career table.
