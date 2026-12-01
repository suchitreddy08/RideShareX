const roleInputs = document.querySelectorAll('input[name="role"]');
const vehicleField = document.querySelector("#vehicle-field");

roleInputs.forEach((input) => {
    input.addEventListener("change", () => {
        if (!vehicleField) return;
        const isDriver = input.value === "driver" && input.checked;
        vehicleField.classList.toggle("hidden", !isDriver);
        const vehicleInput = vehicleField.querySelector("input");
        vehicleInput.required = isDriver;
    });
});

document.querySelectorAll(".flash").forEach((flash) => {
    window.setTimeout(() => {
        flash.style.opacity = "0";
        flash.style.transition = "opacity 300ms";
        window.setTimeout(() => flash.remove(), 300);
    }, 4000);
});
