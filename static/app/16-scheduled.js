/* Fusion's dated board and staff tabs share the same departure view. */
const scheduleUTC = seconds => new Date(seconds * 1000).toISOString().slice(0, 16).replace("T", " ") + "Z";

function scheduleTable(headings, rows) {
  return `<div class="sch-scroll"><table><thead><tr>${headings.map(h => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.join("") || `<tr><td colspan="${headings.length}">No entries yet.</td></tr>`}</tbody></table></div>`;
}

function departureRows(departures, staff) {
  return scheduleTable(["Service", "Departure", "Arrival", "Subfleet", "Status", staff ? "Operations" : "Aircraft"], departures.map(d => {
    const s = d.schedule, choices = d.choices || [], available = choices.filter(c => !c.reason);
    const delay = d.delay_min ? `<small>+${d.delay_min} min</small>` : "";
    const reason = d.reason || (!available.length && "No available aircraft");
    let controls = "";
    if (staff) {
      controls = `<details><summary>History · v${d.revision}</summary>${d.events.map(e =>
        `<small>${scheduleUTC(e.at)} · ${esc(e.actor)} · ${esc(e.action)} ${esc(e.registration)}</small>`).join("")}</details>`;
      if (d.status === "Open") controls += `<form data-op="delay" class="row">
        <input aria-label="Delay in minutes" type="number" name="delay_min" min="0" max="1440" required value="${d.delay_min}">
        <button class="btn ghost small">Set delay (min)</button></form>`;
      if (["Open", "Reserved"].includes(d.status)) controls += `<button class="btn ghost small" data-act="cancel">Cancel departure</button>`;
    } else if (d.status === "Open") {
      controls = `${reason ? `<b>${esc(reason)}</b>` : `<form class="row" data-op="reserve">
        <select aria-label="Aircraft for ${esc(s.number)}" name="reg">${available.map(c => `<option>${esc(c.reg)}</option>`).join("")}</select>
        <button class="btn small">Reserve</button></form>`}
        ${choices.filter(c => reason || c.reason).map(c => `<small>${esc(c.reason?.startsWith(c.reg + " ") ? c.reason : `${c.reg} · ${c.reason || "Available"}`)}</small>`).join("")}`;
    }
    const station = (icao, clock, zone, stamp) => `<td><strong>${esc(icao)} · ${esc(clock)}</strong>
      <small>${esc(zone)}</small><small>${scheduleUTC(stamp)}</small></td>`;
    return `<tr data-dep="${d.id}"><td><strong>${esc(s.number)}</strong><small>${d.service_date}</small>${staff ? esc(d.service) : ""}</td>
      ${station(s.origin, s.departure, s.origin_zone, d.dep_utc)}
      ${station(s.destination, s.arrival + (s.arrival_day ? ` (${s.arrival_day > 0 ? "+" : ""}${s.arrival_day}d)` : ""), s.destination_zone, d.arr_utc)}
      <td>${esc(s.subfleet)}<small>B738P</small></td><td><b>${esc(d.status)}${d.mine ? " · Yours" : ""}</b>${delay}
      <small>${esc(d.registration)} ${esc(d.pilot_id)}</small>${d.pirep_id ? `PIREP #${d.pirep_id}` : ""}</td><td>${controls}</td></tr>`;
  }));
}

function scheduleList(data, staff) {
  return `<section class="panel"><div class="row"><h2>${staff ? "Dated departures" : "Scheduled flights"}</h2>
    <button class="btn ghost small" data-act="refresh">Refresh</button></div>
    <p class="muted">${staff ? "" : `Pilot station · ${esc(data.location || "Unassigned")} &nbsp; / &nbsp; `}Scheduled times are local to each airport. Delays are shown separately.</p>
    <div class="row sch-filters"><input type="search" aria-label="Search flights" placeholder="Flight, airport or subfleet">
    <input type="date" aria-label="Service date">
    <select aria-label="Departure status"><option value="">All statuses</option>
    ${[...new Set(data.departures.map(d => d.status))].map(status => `<option>${esc(status)}</option>`).join("")}</select></div>
    <div class="sch-results"></div></section>`;
}

function filterSchedules(root, data, staff) {
  const [search, date, status] = root.querySelectorAll(".sch-filters > *");
  function update() {
    const rows = data.departures.filter(d => {
      const s = d.schedule;
      return (!date.value || date.value === d.service_date) && (!status.value || status.value === d.status) &&
        [s.number, s.origin, s.destination, s.subfleet].join(" ").includes(search.value.toUpperCase().trim());
    });
    root.querySelector(".sch-results").innerHTML = rows.length ? departureRows(rows, staff) : "<p>No matching departures.</p>";
  }
  search.oninput = date.onchange = status.onchange = update;
  update();
}

function scheduleRelease(b) {
  const r = b.release;
  return `<section class="panel sch-release"><div class="kicker">${b.started ? "Started" : b.signed ? "Release signed" : "Reserved · Review your release"}</div>
    <h2>${esc(r.number)} &nbsp; ${esc(r.origin)} → ${esc(r.destination)}</h2>
    <p>${esc(r.reg)} · ${esc(r.variant)} · ${esc(r.subfleet)} &nbsp; / &nbsp; ${scheduleUTC(r.dep_utc)} → ${scheduleUTC(r.arr_utc)} · Delay ${r.delay_min} min</p>
    <p class="muted">Simulation only. No commercial loads or settlement. ${b.signed ? "Use your configured ACARS recorder for this flight." : "Check the route, aircraft and times before signing."}</p>
    ${b.started ? "" : `<div class="row">${b.signed ? "" : '<button class="btn" data-act="sign">Sign release</button>'}
    <button class="btn ghost" data-act="release">Release booking</button></div>`}</section>`;
}

async function loadScheduled(host) {
  try {
    const data = await api("/api/departures"), b = data.booking;
    if (!data.departures.length && host.id === "scheduledBoard") {
      host.hidden = true;
      renderMissions();
      return;
    }
    host.hidden = false;
    if (host.id === "scheduledBoard") renderMissions();
    host.innerHTML = `<div class="sch"><div class="profile-bar"><h1>Flight board</h1></div>
      ${b ? scheduleRelease(b) : ""}${scheduleList(data, false)}</div>`;
    const root = host.firstElementChild;
    filterSchedules(root, data, false);
    async function act(button, path, body, method = "POST") {
      button.disabled = true;
      try {
        if (path) await api(path, {method, body});
        await refreshCore({profileOnly: true});
        await loadScheduled(host);
      } catch (e) { toast(e.message); button.disabled = false; }
    }
    root.onsubmit = e => {
      e.preventDefault();
      const form = e.target;
      act(form.querySelector("button"), `/api/departures/${form.closest("tr").dataset.dep}/reserve`, {reg: form.elements.reg.value});
    };
    root.onclick = e => {
      const button = e.target.closest("[data-act]");
      if (!button) return;
      const action = button.dataset.act;
      if (action === "refresh") act(button);
      if (action === "sign") act(button, "/api/dispatch/sign", {requested_at: b.requested_at, revision: b.revision, reviewed: true});
      if (action === "release" && confirm("Release your aircraft and reopen the flight?"))
        act(button, "/api/booking", {requested_at: b.requested_at}, "DELETE");
    };
  } catch (e) { toast(e.message); }
}


async function staffSchedule(edit = {}) {
  const host = $("#staffBody"), tab = S.staffTab;
  try {
    const data = await api("/api/staff/schedule");
    if (!host.isConnected || tab !== S.staffTab) return;
    const v = data.variant, p = v.profile, s = edit.service || {}, f = edit.aircraft || {}, group = edit.group || {};
    const input = (label, name, value, type = "text", attrs = "required") =>
      `<label>${label}<input type="${type}" name="${name}" value="${esc(value)}" ${attrs}></label>`;
    const active = item => `<label class="row"><input type="checkbox" name="active" ${item.active ? "checked" : ""}> Active</label>`;
    const state = item => item.active ? "Active" : "Inactive";
    const groups = item => `<label>Subfleet<select name="subfleet" required><option value="">Choose…</option>
      ${data.groups.map(g => `<option value="${esc(g.code)}" ${g.code === item.subfleet ? "selected" : ""}>${esc(g.code)} · ${esc(g.name)}</option>`).join("")}</select></label>`;
    const form = (op, title, body, label, editing = false) => `<section class="panel"><h2>${title}</h2><form data-op="${op}">
      ${body}<div class="row"><button class="btn">${label}</button>
      ${editing ? '<button type="button" class="btn ghost" data-act="refresh">Discard edits</button>' : ""}</div></form></section>`;
    const button = (label, action, i) => `<button class="btn small ghost" data-act="${action}" data-index="${i}">${label}</button>`;
    let html;
    if (tab === "variant") {
      html = form("variant", esc(v.name), `<p>${esc(v.icao)} · ${esc(v.code)} · ${state(v)} &nbsp; / &nbsp; ${esc(v.weights_source)}</p>
        ${scheduleTable(["OEW", "Max zero fuel", "Max takeoff", "Max landing", "Payload limit", "Usable fuel"],
        [`<tr>${["oew", "mzfw", "mtow", "mlw", "max_payload", "fuel_capacity"].map(k => `<td>${fmt(v[k + "_lbs"])} lb</td>`).join("")}</tr>`])}
        <p class="muted">Provisional simulation limits · ${fmt(v.range_nm)} nm range · ${fmt(v.min_rwy_ft)} ft minimum runway</p>
        ${active(v)}<h3>Simulator profile</h3><p class="muted">Optional. Enter the approved addon and weight assumptions together. This does not send a flight plan.</p>
        <div class="sch-grid">${[["Platform","platform"],["Developer","developer"],["Model","model"],["Addon version","version"],
          ["SimBrief reference (optional)","simbrief_ref"],["Weight assumptions","weight_notes"]].map(([label,k]) => input(label,k,p[k],"text",'maxlength="120"')).join("")}</div>`, "Save variant");
    } else if (tab === "subfleets") {
      html = form("subfleet", group.code ? "Edit subfleet" : "Subfleets · " + esc(v.code), `<div class="sch-grid">
        ${input("Code", "code", group.code, "text", group.code ? "readonly" : "required")}
        ${input("Display name", "name", group.name)}${input("Notes", "notes", group.notes, "text", "")}${active(group)}</div>`,
        "Save subfleet", group.code) + scheduleTable(["Code", "Subfleet", "Status", "Notes", ""], data.groups.map((g,i) =>
          `<tr><td>${esc(g.code)}</td><td>${esc(g.name)}</td><td>${state(g)}</td><td>${esc(g.notes)}</td><td>${button("Edit","group",i)}</td></tr>`));
      html += form("aircraft", f.reg ? "Change membership" : "Passenger aircraft", `<div class="sch-grid">
        ${input("Registration", "reg", f.reg, "text", f.reg ? "readonly" : "required")}
        ${groups(f)}${input("Initial airport", "location", f.location, "text", f.reg ? "disabled" : "required")}</div>`,
        f.reg ? "Save membership" : "Add aircraft", f.reg) +
        scheduleTable(["Aircraft", "Subfleet", "Station", "Status", "Hours / cycles", ""], data.aircraft.map((a,i) =>
          `<tr><td>${esc(a.reg)} · ${esc(a.ownership)}<small>${esc(a.asset_id)}</small></td><td>${esc(a.subfleet)}</td><td>${esc(a.location)}</td>
          <td>${esc(a.status)}</td><td>${a.hours.toFixed(1)} / ${a.cycles}</td><td>${button("Reassign","aircraft",i)}</td></tr>`));
    } else if (tab === "timetable") {
      const days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
      html = form("service", s.id ? "Edit scheduled service" : "New scheduled passenger service", `<div class="sch-grid">
        ${input("Service ID", "id", s.id, "text", s.id ? "readonly" : "required")}
        ${input("Flight number", "number", s.number)}${groups(s)}${active(s)}
        ${input("From (ICAO)", "origin", s.origin)}${input("Departure", "departure", s.departure, "time")}
        ${input("Origin time zone", "origin_zone", s.origin_zone, "text", 'required placeholder="America/New_York"')}
        ${input("First service date", "start", s.start, "date")}
        ${input("To (ICAO)", "destination", s.destination)}${input("Arrival", "arrival", s.arrival, "time")}
        ${input("Arrival time zone", "destination_zone", s.destination_zone, "text", 'required placeholder="America/Chicago"')}
        ${input("Last date (optional)", "end", s.end, "date", "")}
        ${input("Arrival day offset", "arrival_day", s.arrival_day ?? 0, "number", 'min="-1" max="2" required')}
        <div class="row sch-days">${days.map((day,i) => `<label><input type="checkbox" name="days" value="${i+1}" ${s.days?.includes(i+1) ? "checked" : ""}> ${day}</label>`).join("")}</div></div>
        <p class="muted">Publish up to ${data.horizon} days from today. Edits and deactivation leave published departures unchanged.</p>`, "Save service", s.id) +
        scheduleTable(["Service", "Local times", "Subfleet", "Effective dates", "Status", ""], data.services.map((item,i) =>
          `<tr><td><b>${esc(item.number)}</b><small>${esc(item.id)} · v${item.revision}</small></td>
          <td>${esc(item.origin)} ${item.departure} → ${esc(item.destination)} ${item.arrival}<small>${item.days.map(n => days[n-1]).join(" ")}</small></td>
          <td>${esc(item.subfleet)}</td><td>${item.start} → ${item.end || "Open"}</td><td>${state(item)}</td>
          <td>${button("Edit","service",i)} ${item.active ? button("Publish","publish",i) : ""}</td></tr>`));
    } else html = scheduleList(data, true);

    host.innerHTML = `<div class="sch">${html}</div>`;
    const root = host.firstElementChild;
    if (tab === "departures") filterSchedules(root, data, true);
    async function save(btn, op, body) {
      btn.disabled = true;
      try {
        const res = await api("/api/staff/schedule/" + op, {method:"POST", body});
        toast(op === "publish" ? `Published ${res.published} new departures.` : "Changes saved.");
        if (host.isConnected && tab === S.staffTab) staffSchedule();
      } catch (e) { toast(e.message); btn.disabled = false; }
    }
    root.onsubmit = e => {
      e.preventDefault();
      const form = e.target, op = form.dataset.op, fields = new FormData(form);
      const body = {...Object.fromEntries(fields), active: fields.has("active")};
      if (op === "subfleet") body.variant = v.code;
      if (op === "aircraft") body.asset_id = f.asset_id;
      if (op === "service") Object.assign(body, {revision: s.revision || 0, days: fields.getAll("days").map(Number), arrival_day: Number(body.arrival_day)});
      const btn = form.querySelector("button");
      if (op === "delay") save(btn, "departure", {id: form.closest("tr").dataset.dep, action: op, delay_min: Number(body.delay_min)});
      else save(btn, op, body);
    };
    root.onclick = e => {
      const btn = e.target.closest("[data-act]");
      if (!btn) return;
      const {act, index} = btn.dataset;
      if (act === "refresh") staffSchedule();
      if (act === "publish") save(btn, act, {id:data.services[index].id});
      if (act === "cancel" && confirm("Cancel this departure and release any reservation?"))
        save(btn, "departure", {action:act, id:btn.closest("tr").dataset.dep});
      const list = {service:data.services, group:data.groups, aircraft:data.aircraft}[act];
      if (list) { staffSchedule({[act]:list[index]}); host.scrollIntoView(); }
    };
  } catch (e) { toast(e.message); }
}
