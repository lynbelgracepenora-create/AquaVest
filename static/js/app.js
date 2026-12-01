
const $ = s => document.querySelector(s);

const esc = v => String(v ?? '').replace(
    /[&<>"']/g,
    c => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[c])
);

// DATABASE SCHEMAS

const schemas = {
    fishponds: {
        pond_name: 'text',
        location: 'text',
        pond_size: 'number',
        water_type: [
            'Freshwater',
            'Brackish water',
            'Saltwater'
        ],
        capacity: 'integer',
        status: [
            'Active',
            'Maintenance',
            'Inactive'
        ]
    },

    fish_batches: {
        pond_ref: 'fishponds',
        species: 'text',
        stocking_date: 'date',
        initial_quantity: 'integer',
        mortality_count: 'zero',
        status: [
            'Growing',
            'Ready',
            'Closed'
        ]
    },

    harvests: {
        batch_ref: 'fish_batches',
        harvest_date: 'date',
        fish_quantity: 'integer',
        weight_kg: 'number',
        price_per_kg: 'money',
        status: [
            'Scheduled',
            'Completed',
            'Cancelled'
        ]
    }
};

// NAVIGATION

const pages = {
    overview: ['Overview', '▦'],
    fishponds: ['Fishponds', '≋'],
    fish_batches: ['Fish Batches', '♧'],
    harvests: ['Harvests', '▣'],
    reports: ['Reports', '▥']
};

let data = {};
let page = 'overview';
let query = '';
let filter = '';
let cards = false;
let editing = null;
let busy = false;

const label = k => k.replaceAll('_', ' ')
    .replace(/\b\w/g, c => c.toUpperCase());

const money = n => Number(n || 0).toLocaleString(
    'en-PH',
    {
        style: 'currency',
        currency: 'PHP'
    }
);

const num = n => Number(n || 0).toLocaleString();

// BACKEND API

async function api(path, options = {}) {
    const r = await fetch('/api/' + path, {
        ...options,
        headers: {
            'Content-Type': 'application/json'
        }
    });

    let j;

    try {
        j = await r.json();
    } catch {
        throw Error('Server returned an invalid response');
    }

    if (!r.ok) {
        throw Error(j.error || 'Request failed');
    }

    return j;
}

// NOTIFICATIONS

let timer;

function toast(s) {
    $('#toast').textContent = s;
    $('#toast').style.display = 'block';

    clearTimeout(timer);

    timer = setTimeout(() => {
        $('#toast').style.display = 'none';
    }, 4000);
}

// LOAD FIRESTORE RECORDS

async function refresh() {
    try {
        const rows = await Promise.all(
            Object.keys(schemas).map(k => api(k))
        );

        Object.keys(schemas).forEach((k, i) => {
            data[k] = rows[i];
        });

        $('#connection').textContent =
            '● Firestore connected';

        render();

        return true;

    } catch (e) {
        $('#connection').textContent = 'Connection error';

        $('#content').innerHTML = `
            <div class="panel empty">
                ${esc(e.message)}
                <button id="retry">Retry</button>
            </div>
        `;

        $('#retry').onclick = refresh;

        return false;
    }
}

function go(k) {
    page = k;
    query = '';
    filter = '';
    render();
}

function nameOf(k, id) {
    const r = (data[k] || []).find(x => x.id === id);

    return r
        ? (r.pond_name || r.species)
        : id;
}

function value(k, v) {
    if (k === 'pond_ref') {
        return nameOf('fishponds', v);
    }

    if (k === 'batch_ref') {
        return nameOf('fish_batches', v);
    }

    if (['total_revenue', 'price_per_kg'].includes(k)) {
        return money(v);
    }

    return v;
}

// FISHPOND CARDS

function pond(p, actions = '') {
    const percent = Math.min(
        100,
        100 * p.current_population / p.capacity
    ) || 0;

    return `
        <article class="pond">

            <div class="pond-art"></div>

            <h2>${esc(p.pond_name)}</h2>

            <span class="tag">
                ${esc(p.status)}
            </span>

            <p>
                ${esc(p.location)} · ${esc(p.water_type)}
            </p>

            <div class="track">
                <i style="width:${percent}%"></i>
            </div>

            <small>
                ${num(p.current_population)}
                / ${num(p.capacity)} fish
            </small>

            ${actions}

        </article>
    `;
}

// DASHBOARD STATISTICS

function stats() {
    const p = data.fishponds;
    const b = data.fish_batches;

    const h = data.harvests.filter(
        x => x.status === 'Completed'
    );

    return [
        [
            'Total fishponds',
            p.length
        ],
        [
            'Fish population',
            num(b.reduce(
                (a, x) => a + x.current_population, 0
            ))
        ],
        [
            'Total harvest',
            num(h.reduce(
                (a, x) => a + x.weight_kg, 0
            )) + ' kg'
        ],
        [
            'Harvest revenue',
            money(h.reduce(
                (a, x) => a + x.total_revenue, 0
            ))
        ]
    ];
}

// HARVEST CHART

function chart() {
    const groups = {};

    for (const h of data.harvests.filter(
        x => x.status === 'Completed'
    )) {
        const k = h.harvest_date.slice(0, 7);

        groups[k] = (groups[k] || 0) + h.weight_kg;
    }

    const max = Math.max(
        1,
        ...Object.values(groups)
    );

    return Object.keys(groups).sort().map(k => `
        <div class="barrow">

            ${esc(k)} · ${num(groups[k])} kg

            <div class="track">
                <i style="width:${groups[k] / max * 100}%"></i>
            </div>

        </div>
    `).join('') ||
        '<p class="empty">No completed harvests yet.</p>';
}

// MAIN INTERFACE

function render() {
    $('#title').textContent = pages[page][0];

    $('#nav').innerHTML = Object.entries(pages)
        .map(([k, [n, i]]) => `
            <button
                data-page="${k}"
                title="${n}"
                aria-label="${n}"
                class="${page === k ? 'active' : ''}">

                ${i}<span>${n}</span>

            </button>
        `).join('');

    if (!data.fishponds) return;

    const metrics = `
        <div class="grid">

            ${stats().map(([n, v]) => `
                <article class="stat">
                    <small>${n}</small>
                    <strong>${v}</strong>
                    <small>Farm overview</small>
                </article>
            `).join('')}

        </div>
    `;

    // OVERVIEW

    if (page === 'overview') {

        $('#content').innerHTML = `

            <div class="hero">

                <div>
                    <small>SMART AQUACULTURE</small>

                    <h2>
                        Grow better. Harvest smarter.
                    </h2>

                    <p>
                        Monitor your fish farm in one
                        connected workspace.
                    </p>
                </div>

                <svg viewBox="0 0 200 120"
                     aria-hidden="true">

                    <g fill="#9bdddc" opacity=".8">

                        <path d="M20 40 Q70 -5 125 40
                                 Q70 85 20 40 L0 15 V65Z"/>

                        <circle cx="104" cy="35" r="4"
                                fill="#092c3e"/>

                        <path d="M90 90 Q130 55 175 90
                                 Q130 125 90 90 L72 70 V110Z"/>

                    </g>

                    <g fill="none"
                       stroke="#fff"
                       opacity=".4">

                        <circle cx="155" cy="20" r="8"/>
                        <circle cx="180" cy="42" r="5"/>

                    </g>

                </svg>

            </div>

            ${metrics}

            <div class="bento">

                <article class="panel">

                    <h2>Harvest performance</h2>

                    ${chart()}

                </article>

                <article class="panel">

                    <div class="heading">

                        <h2>Fishpond monitoring</h2>

                        <button data-page="fishponds">
                            View all
                        </button>

                    </div>

                    <div class="ponds">

                        ${data.fishponds.slice(0, 2)
                            .map(p => pond(p))
                            .join('') || 'No ponds yet'}

                    </div>

                </article>

            </div>
        `;

        return;
    }

    // REPORTS

    if (page === 'reports') {

        $('#content').innerHTML = `

            <div class="toolbar">

                <button id="print">
                    Print report
                </button>

                <button id="csv">
                    Export harvest CSV
                </button>

            </div>

            ${metrics}

            <div class="panel">

                <h2>Monthly completed harvests</h2>

                ${chart()}

            </div>
        `;

        return;
    }

    // CRUD MANAGEMENT

    $('#content').innerHTML = `

        <div class="toolbar">

            <input
                id="search"
                placeholder="Search records…"
                value="${esc(query)}">

            <select id="filter">

                <option value="">All statuses</option>

                ${schemas[page].status.map(s => `
                    <option ${s === filter ? 'selected' : ''}>
                        ${s}
                    </option>
                `).join('')}

            </select>

            ${page === 'fishponds' ? `
                <button id="view">
                    ${cards ? 'Table view' : 'Card view'}
                </button>
            ` : ''}

            <button class="primary" id="add">
                + Add record
            </button>

        </div>

        <div id="records"></div>
    `;

    renderRows();
}

// DISPLAY RECORDS

function renderRows() {

    const rows = data[page].filter(r =>

        (!filter || r.status === filter) &&

        Object.entries(r).some(([k, v]) =>
            String(value(k, v))
                .toLowerCase()
                .includes(query.toLowerCase())
        )
    );

    const keys = Object.keys(schemas[page]);

    if (page === 'fish_batches' || page === 'fishponds') {
        keys.push('current_population');
    }

    if (page === 'harvests') {
        keys.push('total_revenue');
    }

    const actions = r => `

        <div class="actions">

            <button data-action="view"
                    data-id="${esc(r.id)}">
                View
            </button>

            <button data-action="edit"
                    data-id="${esc(r.id)}">
                Edit
            </button>

            <button class="danger"
                    data-action="delete"
                    data-id="${esc(r.id)}">
                Delete
            </button>

        </div>
    `;

    if (!rows.length) {

        $('#records').innerHTML = `
            <div class="panel empty">
                No records found.
            </div>
        `;

        return;
    }

    if (page === 'fishponds' && cards) {

        $('#records').innerHTML = `
            <div class="ponds">
                ${rows.map(r => pond(r, actions(r))).join('')}
            </div>
        `;

        return;
    }

    $('#records').innerHTML = `

        <div class="panel tablewrap">

            <table>

                <thead>
                    <tr>

                        ${keys.map(k => `
                            <th>${label(k)}</th>
                        `).join('')}

                        <th>Actions</th>

                    </tr>
                </thead>

                <tbody>

                    ${rows.map(r => `

                        <tr>

                            ${keys.map(k => `
                                <td>
                                    ${k === 'status'
                                        ? '<span class="tag">' +
                                          esc(r[k]) + '</span>'
                                        : esc(value(k, r[k]))}
                                </td>
                            `).join('')}

                            <td>${actions(r)}</td>

                        </tr>

                    `).join('')}

                </tbody>

            </table>

        </div>
    `;
}

// CREATE, EDIT AND VIEW MODAL

function openForm(r = null, read = false) {

    editing = r?.id || null;

    $('#modalTitle').textContent = read
        ? 'Record details'
        : r
            ? 'Edit record'
            : 'Add record';

    $('#formError').textContent = '';
    $('#save').hidden = read;

    if (read) {

        $('#fields').innerHTML = Object.entries(r)
            .map(([k, v]) => `
                <div>
                    <small>${label(k)}</small>
                    <p>${esc(value(k, v))}</p>
                </div>
            `).join('');

    } else {

        $('#fields').innerHTML = Object.entries(schemas[page])
            .map(([k, t]) => {

                const v = r?.[k] ??
                    (t === 'zero' ? '0' : '');

                const opts = Array.isArray(t)
                    ? t.map(x => [x, x])
                    : schemas[t]
                        ? (data[t] || []).map(x => [
                            x.id,
                            x.pond_name || x.species
                        ])
                        : null;

                return `
                    <label>

                        ${label(k)}

                        ${opts ? `

                            <select required name="${k}">

                                <option value="">
                                    Select…
                                </option>

                                ${opts.map(([a, b]) => `
                                    <option
                                        value="${esc(a)}"
                                        ${a === v ? 'selected' : ''}>
                                        ${esc(b)}
                                    </option>
                                `).join('')}

                            </select>

                        ` : `

                            <input
                                required
                                name="${k}"
                                type="${['text', 'date'].includes(t)
                                    ? t : 'number'}"

                                ${['integer', 'zero', 'number', 'money']
                                    .includes(t) ? `
                                        min="${t === 'integer'
                                            ? 1
                                            : t === 'number'
                                                ? 0.01 : 0}"

                                        step="${['integer', 'zero']
                                            .includes(t) ? 1 : 0.01}"
                                    ` : ''}

                                value="${esc(v)}">

                        `}

                    </label>
                `;
            }).join('');
    }

    $('#modal').showModal();
}

// SAVE RECORD

$('#form').onsubmit = async e => {

    e.preventDefault();

    if (busy || $('#save').hidden) return;

    busy = true;

    $('#save').disabled = true;

    try {

        await api(
            page + (
                editing
                    ? '/' + encodeURIComponent(editing)
                    : ''
            ),
            {
                method: editing ? 'PUT' : 'POST',
                body: JSON.stringify(
                    Object.fromEntries(
                        new FormData(e.target)
                    )
                )
            }
        );

        $('#modal').close();

        toast('Record saved');

        await refresh();

    } catch (e) {

        $('#formError').textContent = e.message;

    } finally {

        busy = false;

        $('#save').disabled = false;
    }
};

// CLOSE MODAL

$('#close').onclick = $('#cancel').onclick = () => {

    if (!busy) {
        $('#modal').close();
    }
};

$('#modal').addEventListener('cancel', e => {

    if (busy) e.preventDefault();
});

// BUTTON INTERACTIONS

document.addEventListener('click', async e => {

    const b = e.target.closest('button');

    if (!b) return;

    if (b.dataset.page) {
        go(b.dataset.page);
        return;
    }

    if (b.id === 'add') {
        openForm();
    }

    if (b.id === 'view') {
        cards = !cards;
        render();
    }

    if (b.id === 'print') {
        window.print();
    }

    // EXPORT CSV

    if (b.id === 'csv') {

        const keys = [
            'id',
            ...Object.keys(schemas.harvests),
            'total_revenue'
        ];

        const cell = v => '"' +
            String(v ?? '')
                .replace(/^[=+@\-\t\r]/, "'$&")
                .replaceAll('"', '""') + '"';

        const csv = [
            keys.join(','),
            ...data.harvests.map(r =>
                keys.map(k => cell(r[k])).join(',')
            )
        ].join('\n');

        const url = URL.createObjectURL(
            new Blob([csv], {
                type: 'text/csv'
            })
        );

        const a = document.createElement('a');

        a.href = url;
        a.download = 'harvests.csv';

        a.click();

        URL.revokeObjectURL(url);
    }

    // VIEW, EDIT AND DELETE

    if (b.dataset.action && !busy) {

        const id = b.dataset.id;

        try {

            if (b.dataset.action === 'delete') {

                if (!confirm(
                    'Delete this record? This cannot be undone.'
                )) return;

                busy = true;

                await api(
                    page + '/' + encodeURIComponent(id),
                    {
                        method: 'DELETE'
                    }
                );

                toast('Record deleted');

                await refresh();

            } else {

                const r = await api(
                    page + '/' + encodeURIComponent(id)
                );

                openForm(
                    r,
                    b.dataset.action === 'view'
                );
            }

        } catch (e) {

            toast(e.message);

        } finally {

            busy = false;
        }
    }
});

// SEARCH AND FILTER

document.addEventListener('input', e => {

    if (e.target.id === 'search') {
        query = e.target.value;
        renderRows();
    }
});

document.addEventListener('change', e => {

    if (e.target.id === 'filter') {
        filter = e.target.value;
        renderRows();
    }
});

// COLLAPSIBLE SIDEBAR

$('#collapse').onclick = () => {

    document.body.classList.toggle('collapsed');
};

// DARK AND LIGHT MODE

$('#theme').onclick = () => {

    document.body.classList.toggle('dark');

    localStorage.setItem(
        'theme',
        document.body.classList.contains('dark')
            ? 'dark'
            : 'light'
    );
};

if (localStorage.getItem('theme') === 'dark') {

    document.body.classList.add('dark');
}

// INITIALIZE APPLICATION

render();
refresh();
