const API_BASE = window.API_BASE || "http://127.0.0.1:8000";

const state = {
  users: [],
  teams: [],
  members: [],
  todos: [],
  // 当前选中团队是成员和待办接口调用的边界。 / The selected team is the boundary for member and todo API calls.
  selectedTeamId: null,
  status: "all",
};

const elements = {
  message: document.querySelector("#message"),
  refreshButton: document.querySelector("#refreshButton"),
  userForm: document.querySelector("#userForm"),
  usernameInput: document.querySelector("#usernameInput"),
  usersList: document.querySelector("#usersList"),
  teamForm: document.querySelector("#teamForm"),
  teamNameInput: document.querySelector("#teamNameInput"),
  teamsList: document.querySelector("#teamsList"),
  currentTeamTitle: document.querySelector("#currentTeamTitle"),
  teamWorkspace: document.querySelector("#teamWorkspace"),
  memberForm: document.querySelector("#memberForm"),
  memberUserSelect: document.querySelector("#memberUserSelect"),
  membersList: document.querySelector("#membersList"),
  todoForm: document.querySelector("#todoForm"),
  todoTitleInput: document.querySelector("#todoTitleInput"),
  todosList: document.querySelector("#todosList"),
  filters: document.querySelectorAll("[data-status]"),
};

function showMessage(text, isSuccess = false) {
  elements.message.textContent = text;
  elements.message.classList.toggle("success", isSuccess);
}

function validateText(value, label, maxLength) {
  const trimmed = value.trim();
  if (!trimmed || trimmed.length > maxLength) {
    throw new Error(`${label} must be 1-${maxLength} characters.`);
  }
  return trimmed;
}

async function request(path, options = {}) {
  // 统一处理 API 错误，避免各处重复解析 FastAPI 响应。 / Centralize API error handling so the UI does not parse FastAPI responses repeatedly.
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const data = await response.json();
      detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch (_) {
      // 无 JSON 响应体时保留 HTTP 状态文本。 / Keep the HTTP status text when the response has no JSON body.
    }
    throw new Error(`${response.status}: ${detail}`);
  }
  if (response.status === 204) {
    return null;
  }
  return response.json();
}

function currentTeam() {
  return state.teams.find((team) => team.id === state.selectedTeamId);
}

async function loadUsersAndTeams() {
  const [users, teams] = await Promise.all([request("/users"), request("/teams")]);
  state.users = users;
  state.teams = teams;
  // 创建、删除或刷新团队后，保持当前选择仍然有效。 / Keep the selection valid after team creation, deletion, or a full refresh.
  if (!state.selectedTeamId && teams.length > 0) {
    state.selectedTeamId = teams[0].id;
  }
  if (state.selectedTeamId && !teams.some((team) => team.id === state.selectedTeamId)) {
    state.selectedTeamId = teams[0]?.id ?? null;
  }
}

async function loadSelectedTeamData() {
  if (!state.selectedTeamId) {
    state.members = [];
    state.todos = [];
    return;
  }
  // 成员和待办始终通过团队范围契约重新加载。 / Members and todos are always reloaded through the team-scoped contract.
  const [members, todos] = await Promise.all([
    request(`/teams/${state.selectedTeamId}/members`),
    request(`/teams/${state.selectedTeamId}/todos?status=${state.status}`),
  ]);
  state.members = members;
  state.todos = todos;
}

async function refresh() {
  try {
    await loadUsersAndTeams();
    await loadSelectedTeamData();
    render();
    showMessage("已刷新", true);
  } catch (error) {
    showMessage(error.message);
  }
}

function renderUsers() {
  elements.usersList.innerHTML = "";
  for (const user of state.users) {
    const item = document.createElement("li");
    item.textContent = user.username;
    elements.usersList.append(item);
  }
}

function renderTeams() {
  elements.teamsList.innerHTML = "";
  for (const team of state.teams) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = `teamButton${team.id === state.selectedTeamId ? " active" : ""}`;
    button.textContent = team.name;
    button.addEventListener("click", async () => {
      state.selectedTeamId = team.id;
      await loadSelectedTeamData();
      render();
    });
    item.append(button);
    elements.teamsList.append(item);
  }
}

function renderMembers() {
  elements.memberUserSelect.innerHTML = "";
  const memberIds = new Set(state.members.map((member) => member.user_id));
  // 下拉框隐藏已有成员，和后端幂等添加语义保持一致。 / Hide existing members from the select to match the idempotent add-member API.
  const candidates = state.users.filter((user) => !memberIds.has(user.id));
  for (const user of candidates) {
    const option = document.createElement("option");
    option.value = user.id;
    option.textContent = user.username;
    elements.memberUserSelect.append(option);
  }
  elements.memberUserSelect.disabled = candidates.length === 0;

  elements.membersList.innerHTML = "";
  for (const member of state.members) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = member.username;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = "移除";
    remove.addEventListener("click", () => removeMember(member.user_id));
    item.append(name, remove);
    elements.membersList.append(item);
  }
}

function renderTodos() {
  elements.filters.forEach((button) => {
    button.classList.toggle("active", button.dataset.status === state.status);
  });

  elements.todosList.innerHTML = "";
  for (const todo of state.todos) {
    const item = document.createElement("li");
    item.className = "todoItem";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = todo.done;
    checkbox.addEventListener("change", () => updateTodo(todo.id, { done: checkbox.checked }));

    const title = document.createElement("span");
    title.className = `todoTitle${todo.done ? " done" : ""}`;
    title.textContent = todo.title;

    const actions = document.createElement("div");
    actions.className = "todoActions";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.className = "secondary";
    edit.textContent = "编辑";
    edit.addEventListener("click", () => editTodo(todo));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = "删除";
    remove.addEventListener("click", () => deleteTodo(todo.id));
    actions.append(edit, remove);

    item.append(checkbox, title, actions);
    elements.todosList.append(item);
  }
}

function render() {
  renderUsers();
  renderTeams();
  const team = currentTeam();
  elements.currentTeamTitle.textContent = team ? team.name : "请选择团队";
  elements.teamWorkspace.classList.toggle("hidden", !team);
  if (team) {
    renderMembers();
    renderTodos();
  }
}

async function createUser(event) {
  event.preventDefault();
  try {
    const username = validateText(elements.usernameInput.value, "Username", 30);
    await request("/users", { method: "POST", body: JSON.stringify({ username }) });
    elements.userForm.reset();
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function createTeam(event) {
  event.preventDefault();
  try {
    const name = validateText(elements.teamNameInput.value, "Team name", 50);
    const team = await request("/teams", { method: "POST", body: JSON.stringify({ name }) });
    state.selectedTeamId = team.id;
    elements.teamForm.reset();
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function addMember(event) {
  event.preventDefault();
  if (!state.selectedTeamId || !elements.memberUserSelect.value) {
    return;
  }
  try {
    await request(`/teams/${state.selectedTeamId}/members`, {
      method: "POST",
      body: JSON.stringify({ user_id: Number(elements.memberUserSelect.value) }),
    });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function removeMember(userId) {
  try {
    await request(`/teams/${state.selectedTeamId}/members/${userId}`, { method: "DELETE" });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function createTodo(event) {
  event.preventDefault();
  if (!state.selectedTeamId) {
    return;
  }
  try {
    const title = validateText(elements.todoTitleInput.value, "Todo title", 100);
    await request(`/teams/${state.selectedTeamId}/todos`, {
      method: "POST",
      body: JSON.stringify({ title }),
    });
    elements.todoForm.reset();
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function updateTodo(todoId, payload) {
  try {
    // PATCH 保持部分更新语义：调用方只发送 title、done 或两者。 / PATCH stays partial: callers send title, done, or both.
    await request(`/teams/${state.selectedTeamId}/todos/${todoId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function editTodo(todo) {
  const nextTitle = window.prompt("更新待办标题", todo.title);
  if (nextTitle === null) {
    return;
  }
  try {
    const title = validateText(nextTitle, "Todo title", 100);
    await updateTodo(todo.id, { title });
  } catch (error) {
    showMessage(error.message);
  }
}

async function deleteTodo(todoId) {
  if (!window.confirm("确认删除这个待办？")) {
    return;
  }
  try {
    await request(`/teams/${state.selectedTeamId}/todos/${todoId}`, { method: "DELETE" });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

elements.refreshButton.addEventListener("click", refresh);
elements.userForm.addEventListener("submit", createUser);
elements.teamForm.addEventListener("submit", createTeam);
elements.memberForm.addEventListener("submit", addMember);
elements.todoForm.addEventListener("submit", createTodo);
elements.filters.forEach((button) => {
  button.addEventListener("click", async () => {
    state.status = button.dataset.status;
    await loadSelectedTeamData();
    render();
  });
});

refresh();
