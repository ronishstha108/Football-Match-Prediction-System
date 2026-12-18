/**
 * main.js - Client-side UI enhancements for Football Match Prediction System
 */

document.addEventListener("DOMContentLoaded", function () {
    const homeSelect = document.getElementById("homeTeam");
    const awaySelect = document.getElementById("awayTeam");
    const homeAvatar = document.getElementById("homeAvatar");
    const awayAvatar = document.getElementById("awayAvatar");
    const errorBanner = document.getElementById("errorBanner");
    const predictionForm = document.getElementById("predictionForm");
    const btnPredict = document.getElementById("btnPredict");

    if (homeSelect && awaySelect && predictionForm) {
        function validateAndAnimate() {
            const home = homeSelect.value;
            const away = awaySelect.value;

            // Visual feedback on selected team avatars
            if (home && homeAvatar) {
                homeAvatar.style.borderColor = "var(--blue-home)";
                homeAvatar.style.boxShadow = "0 0 20px rgba(56, 189, 248, 0.4)";
            }
            if (away && awayAvatar) {
                awayAvatar.style.borderColor = "var(--red-away)";
                awayAvatar.style.boxShadow = "0 0 20px rgba(248, 113, 113, 0.4)";
            }

            // Prevent user from selecting identical clubs
            if (home && away && home === away) {
                errorBanner.style.display = "flex";
                btnPredict.disabled = true;
                btnPredict.style.opacity = "0.5";
                btnPredict.style.cursor = "not-allowed";
                return false;
            } else {
                errorBanner.style.display = "none";
                btnPredict.disabled = false;
                btnPredict.style.opacity = "1";
                btnPredict.style.cursor = "pointer";
                return true;
            }
        }

        homeSelect.addEventListener("change", validateAndAnimate);
        awaySelect.addEventListener("change", validateAndAnimate);

        predictionForm.addEventListener("submit", function (e) {
            if (!validateAndAnimate()) {
                e.preventDefault();
                return;
            }

            // Visual loading state
            btnPredict.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Simulating Match...';
            btnPredict.style.opacity = "0.85";
        });
    }
});
