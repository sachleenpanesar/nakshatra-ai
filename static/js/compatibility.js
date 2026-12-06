const resolved = { boy: false, girl: false };

async function geoPartner(p) {
    const q = document.getElementById(p + "City").value.trim();
    const st = document.getElementById(p + "Status");
    if (!q) return;
    st.innerText = "Searching village / city...";
    st.style.color = "#fbbf24";
    try {
        const r = await fetch("/api/geocode?city=" + encodeURIComponent(q));
        const d = await r.json();
        if (!d.success) {
            st.innerText = d.error || "Location not found";
            st.style.color = "#f87171";
            return;
        }
        document.getElementById(p + "Lat").value = d.latitude;
        document.getElementById(p + "Lon").value = d.longitude;
        document.getElementById(p + "Tz").value = d.timezone;
        resolved[p] = true;
        st.innerText = "Resolved: " + d.display_name + " (" + d.tz_name + ")";
        st.style.color = "#34d399";
    } catch (e) {
        st.innerText = "Lookup error";
        st.style.color = "#f87171";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    ["boy", "girl"].forEach(p => {
        const inp = document.getElementById(p + "City");
        if (inp) {
            inp.addEventListener("input", () => { resolved[p] = false; });
            inp.addEventListener("keydown", (e) => {
                if (e.key === "Enter") { e.preventDefault(); geoPartner(p); }
            });
        }
    });

    const form = document.getElementById("matchForm");
    if (form) {
        form.addEventListener("submit", async function(e) {
            const needBoy = document.getElementById("boyCity").value.trim() && !resolved.boy;
            const needGirl = document.getElementById("girlCity").value.trim() && !resolved.girl;
            if (needBoy || needGirl) {
                e.preventDefault();
                const btn = document.getElementById("matchBtn");
                btn.disabled = true;
                btn.innerText = "Resolving locations & matching...";
                if (needBoy) await geoPartner("boy");
                if (needGirl) await geoPartner("girl");
                btn.disabled = false;
                form.submit();
            }
        });
    }
});
