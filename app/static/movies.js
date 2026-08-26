const searchInput = document.getElementById("search");
const typeFilter = document.getElementById("type-filter");
const table = document.getElementById("movies-table");

function filterMovies() {
    const search = searchInput.value.toLowerCase();
    const type = typeFilter.value;

    const rows = table.querySelectorAll("tbody tr");

    rows.forEach((row) => {
        const title = row.dataset.title;
        const rowType = row.dataset.type;

        const matchesSearch =
            !search || title.includes(search);

        const matchesType =
            !type || rowType === type;

        row.style.display =
            matchesSearch && matchesType
                ? ""
                : "none";
    });
}

searchInput.addEventListener(
    "input",
    filterMovies,
);

typeFilter.addEventListener(
    "change",
    filterMovies,
);

