let cityResolved = false;

async function lookupCity() {
    const query = document.getElementById("citySearch").value.trim();
    const status = document.getElementById("cityStatus");
    if (!query) return;
    status.innerText = "Searching city...";
    status.style.color = "#fbbf24";
    try {
        const res = await fetch("/api/geocode?city=" + encodeURIComponent(query));
        const data = await res.json();
        if (!data.success) {
            status.innerText = data.error || "City not found.";
            status.style.color = "#f87171";
            return;
        }
        document.getElementById("latitude").value = data.latitude;
        document.getElementById("longitude").value = data.longitude;
        document.getElementById("timezone").value = data.timezone;
        cityResolved = true;
        status.innerText = "Resolved: " + data.display_name.split(",").map(s => s.trim()).filter(s => s && !/\d/.test(s)).join(", ") + " (" + data.tz_name + ")";
        status.style.color = "#34d399";
    } catch (e) {
        status.innerText = "Lookup failed.";
        status.style.color = "#f87171";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const cityInput = document.getElementById("citySearch");
    const form = document.getElementById("birthForm");
    if (cityInput) {
        cityInput.addEventListener("input", () => { cityResolved = false; });
        cityInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter") { e.preventDefault(); lookupCity(); }
        });
    }
    if (form) {
        form.addEventListener("submit", async function(e) {
            const q = cityInput ? cityInput.value.trim() : "";
            if (q && !cityResolved) {
                e.preventDefault();
                const btn = document.getElementById("submitChartBtn");
                btn.disabled = true;
                btn.innerText = "Resolving city...";
                await lookupCity();
                btn.disabled = false;
                btn.innerText = "Generate Interactive Horoscope";
                this.submit();
            }
        });
    }
    const profiles = JSON.parse(localStorage.getItem("daivamarga_profiles") || "[]");
    if (profiles.length > 0 && document.getElementById("savedProfilesBox")) {
        document.getElementById("savedProfilesBox").style.display = "block";
        const list = document.getElementById("savedProfilesList");
        profiles.forEach(p => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "btn btn-outline";
            btn.style.padding = "6px 14px";
            btn.style.fontSize = "0.85rem";
            btn.innerText = p.name + " (" + p.day + "/" + p.month + "/" + p.year + ")";
            btn.onclick = () => {
                ["name","year","month","day","hour","minute","second","latitude","longitude","timezone"].forEach(k => {
                    if (document.getElementById(k) && p[k] !== undefined) document.getElementById(k).value = p[k];
                });
                cityResolved = true;
                form.submit();
            };
            list.appendChild(btn);
        });
    }
});


function toggleUnknownTime(isUnknown) {
    const row = document.getElementById("birthTimeRow");
    if (isUnknown) {
        document.getElementById("hour").value = 12;
        document.getElementById("minute").value = 0;
        document.getElementById("second").value = 0;
        if (row) row.style.display = "none";
    } else {
        if (row) row.style.display = "grid";
    }
}
