const matchFilter = document.querySelector('#match-filter');

if (matchFilter) {
  const rows = [...document.querySelectorAll('#match-table tbody tr')];
  const count = document.querySelector('#match-count');
  matchFilter.closest('.filter').hidden = false;

  const matchesFilter = {
    all: () => true,
    contribution: (goals, assists) => goals + assists > 0,
    goals: (goals) => goals > 0,
    assists: (_, assists) => assists > 0,
  };

  function filterMatches() {
    const includes = matchesFilter[matchFilter.value];
    let visible = 0;
    for (const row of rows) {
      const goals = Number(row.cells[3].textContent);
      const assists = Number(row.cells[4].textContent);
      row.hidden = !includes(goals, assists);
      if (!row.hidden) visible += 1;
    }
    count.textContent = `Showing ${visible} of ${rows.length} matches`;
  }

  matchFilter.addEventListener('change', filterMatches);
  filterMatches();
}
