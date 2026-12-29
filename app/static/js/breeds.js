document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector("form[data-breed-url]");
    if (!form) {
        return;
    }
    const breedInput = form.querySelector("#breed");
    const speciesSelect = form.querySelector("#species");
    const datalist = form.querySelector("#breed-options");
    let timer = null;

    async function updateOptions() {
        const url = new URL(form.dataset.breedUrl, window.location.origin);
        url.searchParams.set("species", speciesSelect.value);
        url.searchParams.set("q", breedInput.value.trim());
        const response = await fetch(url, { credentials: "same-origin" });
        if (!response.ok) {
            return;
        }
        const names = await response.json();
        datalist.replaceChildren(
            ...names.map((name) => {
                const option = document.createElement("option");
                option.value = name;
                return option;
            })
        );
    }

    breedInput.addEventListener("input", () => {
        clearTimeout(timer);
        timer = setTimeout(updateOptions, 250);
    });
    speciesSelect.addEventListener("change", updateOptions);
    updateOptions();
});