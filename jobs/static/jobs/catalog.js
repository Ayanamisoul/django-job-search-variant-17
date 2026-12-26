const sorting = document.querySelector("#sort");
if (sorting) {
    sorting.addEventListener("change", () => sorting.form.requestSubmit());
}
