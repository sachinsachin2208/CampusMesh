const byId = id => document.getElementById(id);

async function api(url, data) {
    const options = data === undefined ? {} : {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    };

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.message || "Request failed.");
    }

    return result;
}

function addText(parent, text) {
    const p = document.createElement("p");
    p.textContent = text;
    parent.appendChild(p);
}

function addButton(parent, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", action);
    parent.appendChild(button);
}

function setupForm(formId, messageId, url, fields) {
    const form = byId(formId);

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const data = {};
        for (const [key, inputId] of Object.entries(fields)) {
            data[key] = byId(inputId).value.trim();
        }

        try {
            const result = await api(url, data);
            byId(messageId).textContent = result.message;
            form.reset();
        } catch (error) {
            byId(messageId).textContent = error.message;
        }
    });
}

// Skill Exchange

byId("start").addEventListener("click", () => {
    byId("studentForm").hidden = false;
    byId("start").hidden = true;
});

setupForm("studentForm", "message", "/students", {
    name: "name",
    teach: "teach",
    learn: "learn"
});

// Student Directory

byId("viewStudents").addEventListener("click", async () => {
    const list = byId("studentList");

    try {
        const students = await api("/students");
        list.textContent = students.length ? "" : "No students yet.";

        students.forEach(student => {
            addText(list,
                `${student.name} | Teaches: ${student.teach} | ` +
                `Learns: ${student.learn}`
            );
        });
    } catch (error) {
        list.textContent = error.message;
    }
});

// Skill Matching

byId("findMatches").addEventListener("click", async () => {
    const list = byId("matchList");
    const normalize = text => text.trim().toLowerCase();

    try {
        const students = await api("/students");
        list.textContent = "";
        let found = false;

        for (let i = 0; i < students.length; i++) {
            for (let j = i + 1; j < students.length; j++) {
                const a = students[i];
                const b = students[j];

                if (
                    normalize(a.teach) === normalize(b.learn) &&
                    normalize(b.teach) === normalize(a.learn)
                ) {
                    addText(list, `${a.name} 🤝 ${b.name}`);
                    found = true;
                }
            }
        }

        if (!found) {
            list.textContent = "No mutual matches found.";
        }
    } catch (error) {
        list.textContent = error.message;
    }
});

// Quick Help Board

setupForm("helpForm", "helpMessage", "/help", {
    name: "helpName",
    topic: "helpTopic"
});

async function loadRequests() {
    const list = byId("helpList");

    try {
        const requests = await api("/help");
        list.textContent = requests.length ? "" : "No requests yet.";

        requests.forEach(item => {
            const card = document.createElement("div");
            card.className = "help-card";

            addText(card, `${item.name} needs help with ${item.topic}`);

            item.replies.forEach(reply => {
                const box = document.createElement("div");
                box.className = "reply";
                box.textContent = `${reply.name}: ${reply.message}`;
                card.appendChild(box);
            });

            addButton(card, "Reply", async () => {
                const name = prompt("Enter your name:");
                if (!name || !name.trim()) return;

                const message = prompt("Enter your reply:");
                if (!message || !message.trim()) return;

                try {
                    await api("/replies", {
                        help_id: item.id,
                        name,
                        message
                    });
                    await loadRequests();
                } catch (error) {
                    alert(error.message);
                }
            });

            list.appendChild(card);
        });
    } catch (error) {
        list.textContent = error.message;
    }
}

byId("loadHelp").addEventListener("click", loadRequests);

// Resource Sharing

setupForm("resourceForm", "resourceMessage", "/resources", {
    name: "resourceName",
    item: "resourceItem"
});

async function loadResources() {
    const list = byId("resourceList");

    try {
        const resources = await api("/resources");
        list.textContent = resources.length ? "" : "No resources yet.";

        resources.forEach(resource => {
            const card = document.createElement("div");
            card.className = "help-card";

            addText(card, `${resource.item} | Owner: ${resource.name}`);
            addText(card, `Status: ${resource.status}`);

            if (resource.status === "Available") {
                addButton(card, "Request Borrow", async () => {
                    const borrower = prompt("Enter borrower name:");
                    if (!borrower || !borrower.trim()) return;

                    try {
                        const result = await api("/borrow", {
                            resource_id: resource.id,
                            borrower: borrower.trim()
                        });

                        byId("resourceMessage").textContent = result.message;
                        await loadBorrow();
                    } catch (error) {
                        byId("resourceMessage").textContent = error.message;
                    }
                });
            }

            list.appendChild(card);
        });
    } catch (error) {
        list.textContent = error.message;
    }
}

byId("loadResources").addEventListener("click", loadResources);

// Borrow Requests

async function updateBorrow(id, action) {
    try {
        const result = await api(`/borrow/${id}`, { action });
        byId("borrowMessage").textContent = result.message;

        await loadBorrow();
        await loadResources();
    } catch (error) {
        byId("borrowMessage").textContent = error.message;
    }
}

async function loadBorrow() {
    const list = byId("borrowList");

    try {
        const requests = await api("/borrow");
        list.textContent = requests.length ? "" : "No borrow requests yet.";

        requests.forEach(item => {
            const card = document.createElement("div");
            card.className = "help-card";

            addText(card, `Item: ${item.item}`);
            addText(card, `Owner: ${item.owner}`);
            addText(card, `Borrower: ${item.borrower}`);
            addText(card, `Status: ${item.status}`);

            if (item.status === "Pending") {
                addButton(card, "Accept", () => updateBorrow(item.id, "Accept"));
                addButton(card, "Reject", () => updateBorrow(item.id, "Reject"));
            }

            if (item.status === "Accepted") {
                addButton(card, "Mark Returned",
                    () => updateBorrow(item.id, "Return"));
            }

            list.appendChild(card);
        });
    } catch (error) {
        list.textContent = error.message;
    }
}

byId("loadBorrow").addEventListener("click", loadBorrow);

// Campus Events Hub

setupForm("eventForm", "eventMessage", "/events", {
    title: "eventTitle",
    organizer: "eventOrganizer",
    event_date: "eventDate",
    venue: "eventVenue"
});

async function loadEvents() {
    const list = byId("eventList");

    try {
        const events = await api("/events");
        list.textContent = events.length ? "" : "No events yet.";

        events.forEach(event => {
            const card = document.createElement("div");
            card.className = "help-card";

            addText(card, `Event: ${event.title}`);
            addText(card, `Organizer: ${event.organizer}`);
            addText(card, `Date: ${event.event_date}`);
            addText(card, `Venue: ${event.venue}`);
            addText(card, `Joined: ${event.joined_count}`);

            addButton(card, "Join Event", async () => {
                const name = prompt("Enter your name:");
                if (!name || !name.trim()) return;

                try {
                    const result = await api(`/events/${event.id}/join`, {
                        name: name.trim()
                    });

                    byId("eventMessage").textContent = result.message;
                    await loadEvents();
                } catch (error) {
                    byId("eventMessage").textContent = error.message;
                }
            });

            list.appendChild(card);
        });
    } catch (error) {
        list.textContent = error.message;
    }
}

byId("loadEvents").addEventListener("click", loadEvents);