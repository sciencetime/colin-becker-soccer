const contributionFilters = {
  all: () => true,
  contribution: (goals, assists) => goals + assists > 0,
  goals: (goals) => goals > 0,
  assists: (_, assists) => assists > 0,
};

function enableMatchFilters(table, count, controls, includes) {
  const rows = [...table.tBodies[0].rows];

  function filterMatches() {
    let visible = 0;
    for (const row of rows) {
      row.hidden = !includes(row.cells);
      if (!row.hidden) visible += 1;
    }
    count.textContent = `Showing ${visible} of ${rows.length} matches`;
  }

  for (const control of controls.querySelectorAll('select')) {
    control.addEventListener('change', filterMatches);
  }
  filterMatches();
  controls.hidden = false;
}

const matchFilter = document.querySelector('#match-filter');
if (matchFilter) {
  enableMatchFilters(
    document.querySelector('#match-table'),
    document.querySelector('#match-count'),
    matchFilter.closest('.filter'),
    (cells) => contributionFilters[matchFilter.value](Number(cells[3].textContent), Number(cells[4].textContent)),
  );
}

const filmSeason = document.querySelector('#film-season');
if (filmSeason) {
  const filmOpponent = document.querySelector('#film-opponent');
  const filmContributions = document.querySelector('#film-contributions');

  enableMatchFilters(
    document.querySelector('#film-table'),
    document.querySelector('#film-count'),
    filmSeason.closest('.filter'),
    (cells) => (!filmSeason.value || filmSeason.value === cells[0].textContent)
      && (!filmOpponent.value || filmOpponent.value === cells[2].textContent)
      && contributionFilters[filmContributions.value](Number(cells[4].textContent), Number(cells[5].textContent)),
  );
}
