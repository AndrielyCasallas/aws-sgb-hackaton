import { FormEvent, useEffect, useMemo, useState, type ReactNode } from "react";
import { PatternFormat } from "react-number-format";
import {
  clearSession,
  createEvent,
  createProject,
  deleteEvent,
  evaluateProject,
  getMyAssignment,
  joinEvent,
  getMyProjects,
  getAdminEvents,
  getEvents,
  getProjects,
  getWinners,
  getStoredUser,
  getToken,
  login,
  register,
  setSession,
  setEventStatus,
  uploadTopics,
  userFromToken,
} from "./api";
import type { Assignment, Event, MyProject, Project, Role, User, Winner } from "./types";

type View = "overview" | "events" | "projects" | "score" | "my-project" | "winners" | "rules";

const roleLabels: Record<Role, string> = {
  participant: "Participante",
  jury: "Jurado",
  admin: "Administrador",
};
function App() {
  const [user, setUser] = useState<User | null>(() => {
    const storedUser = getStoredUser();
    const token = getToken();
    if (!storedUser || !token) return storedUser;
    try {
      return { ...storedUser, role: userFromToken(token) };
    } catch {
      return storedUser;
    }
  });
  const [view, setView] = useState<View>("overview");
  const [toast, setToast] = useState("");

  useEffect(() => {
    const expired = () => setUser(null);
    window.addEventListener("auth-expired", expired);
    return () => window.removeEventListener("auth-expired", expired);
  }, []);

  const notify = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(""), 3200);
  };

  if (!user || !getToken()) {
    return <AuthScreen onAuthenticated={(next) => setUser(next)} notify={notify} />;
  }

  const logout = () => {
    clearSession();
    setUser(null);
  };

  return (
    <div className="app-shell">
      <Sidebar user={user} view={view} setView={setView} logout={logout} />
      <main className="main-content">
        <header className="topbar">
          <div className="mobile-brand"><span className="brand-mark">G</span> game-jam-AWS-Salle</div>
          <button className="topbar-profile" onClick={logout} aria-label="Cerrar sesión">
            <span className="avatar">{user.name[0]?.toUpperCase()}</span>
            <span className="topbar-profile-text">Salir</span>
          </button>
        </header>
        <TopicHeader user={user} />
        {view === "overview" && <Overview user={user} setView={setView} />}
        {view === "events" && <EventsView user={user} notify={notify} />}
        {view === "projects" && <ProjectsView user={user} notify={notify} />}
        {view === "my-project" && <MyProjectView notify={notify} />}
        {view === "score" && <ScoreView notify={notify} />}
        {view === "winners" && <WinnersView notify={notify} />}
        {view === "rules" && <RulesView />}
      </main>
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}

function TopicHeader({ user }: { user: User }) {
  const [assignment, setAssignment] = useState<Assignment | null>(null);

  useEffect(() => {
    if (user.role !== "participant") return;
    const loadAssignment = async () => {
      try {
        const events = await getEvents();
        const currentEvent = events.find((event) => event.is_active) ?? events[0];
        setAssignment(currentEvent ? await getMyAssignment(currentEvent.id) : null);
      } catch {
        setAssignment(null);
      }
    };
    const refresh = () => void loadAssignment();
    void loadAssignment();
    window.addEventListener("assignment-updated", refresh);
    return () => window.removeEventListener("assignment-updated", refresh);
  }, [user.role]);

  if (user.role !== "participant" || !assignment) return null;

  return (
    <div className="assigned-topic-global">
      <div className="assigned-topic-global-inner">
        <div>
          <span className="eyebrow">TEMÁTICA OBLIGATORIA DE TU NIVEL</span>
          <h2>{assignment.topic.name}</h2>
          <p>{assignment.topic.description || "Construye tu mecánica alrededor de este concepto técnico."}</p>
        </div>
        <span className="assigned-topic-icon" aria-hidden="true">✦</span>
      </div>
    </div>
  );
}

function AuthScreen({ onAuthenticated, notify }: { onAuthenticated: (user: User) => void; notify: (message: string) => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    const data = new FormData(event.currentTarget);
    try {
      if (mode === "register") {
        await register({
          name: String(data.get("name")),
          email: String(data.get("email")),
          phone: String(data.get("phone") || "").replace(/\D/g, ""),
          password: String(data.get("password")),
        });
        notify("Cuenta creada. Ahora inicia sesión.");
        setMode("login");
      } else {
        const token = await login(String(data.get("email")), String(data.get("password")));
        const role = userFromToken(token.access_token);
        const current: User = { id: "", name: String(data.get("email")).split("@")[0], email: String(data.get("email")), phone: null, role };
        setSession(token.access_token, current);
        onAuthenticated(current);
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "No se pudo completar la operación");
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="auth-page">
      <div className="auth-decoration"><div className="orb orb-one" /><div className="orb orb-two" /><span className="grid-label">BUILD<br />BOLD<br />IDEAS<span>.</span></span></div>
      <div className="auth-panel">
        <div className="auth-brand"><span className="brand-mark">G</span><span>game-jam-AWS-Salle</span></div>
        <div className="auth-copy"><p className="eyebrow">PLATAFORMA CREATIVA</p><h1>{mode === "login" ? "Convierte ideas<br /><em>en impacto.</em>" : "Únete a la<br /><em>comunidad.</em>"}</h1><p>Tu espacio para crear, colaborar y competir en los mejores hackathons.</p></div>
        <form className="auth-form" onSubmit={submit}>
          {mode === "register" && <label>Nombre completo<input name="name" required placeholder="Tu nombre" /></label>}
          <label>Correo electrónico<input name="email" type="email" required placeholder="tu@email.com" /></label>
          {mode === "register" && <label>Teléfono <span className="optional">opcional · Colombia</span><PatternFormat name="phone" format="### ### ####" mask="_" allowEmptyFormatting placeholder="300 123 4567" /></label>}
          <label>Contraseña<input name="password" type="password" minLength={8} required placeholder="••••••••" /></label>
          {error && <div className="form-error">{error}</div>}
          <button className="primary-button wide" disabled={loading}>{loading ? "Procesando..." : mode === "login" ? "Entrar al workspace  →" : "Crear cuenta  →"}</button>
        </form>
        <p className="switch-auth">{mode === "login" ? "¿Aún no tienes cuenta?" : "¿Ya tienes una cuenta?"} <button onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "Regístrate" : "Inicia sesión"}</button></p>
        <small className="secure-note">● Conexión segura · Acceso protegido</small>
      </div>
    </div>
  );
}

function Sidebar({ user, view, setView, logout }: { user: User; view: View; setView: (view: View) => void; logout: () => void }) {
  const items: { id: View; label: string; icon: string; roles: Role[] }[] = [
    { id: "overview", label: "Resumen", icon: "⌂", roles: ["participant", "jury", "admin"] },
    { id: "events", label: "Eventos", icon: "◈", roles: ["participant", "jury", "admin"] },
    { id: "projects", label: "Proyectos", icon: "▦", roles: ["jury", "admin"] },
    { id: "my-project", label: "Mi proyecto", icon: "♡", roles: ["participant"] },
    { id: "score", label: "Calificar", icon: "✦", roles: ["jury", "admin"] },
    { id: "winners", label: "Ganadores", icon: "🏆", roles: ["admin"] },
    { id: "rules", label: "Reglas", icon: "ⓘ", roles: ["participant", "jury", "admin"] },
  ];
  return <aside className="sidebar"><div className="brand"><span className="brand-mark">G</span><span>game-jam-AWS-Salle</span></div><div className="workspace-label">NAVEGACIÓN</div><nav aria-label="Navegación principal">{items.filter((item) => item.roles.includes(user.role)).map((item) => <button key={item.id} aria-label={item.label} className={view === item.id ? "nav-item active" : "nav-item"} onClick={() => setView(item.id)}><span aria-hidden="true">{item.icon}</span><b>{item.label}</b></button>)}<button className="nav-item nav-logout" onClick={logout} aria-label="Cerrar sesión"><span aria-hidden="true">↗</span><b>Cerrar sesión</b></button></nav><div className="sidebar-bottom"><div className="user-card"><div className="avatar">{user.name[0]?.toUpperCase()}</div><div><strong>{user.name}</strong><span>{roleLabels[user.role]}</span></div></div><span className="version">GAME JAM · AWS SALLE</span></div></aside>;
}

function Overview({ user, setView }: { user: User; setView: (view: View) => void }) {
  const [currentEvent, setCurrentEvent] = useState<Event | null>(null);
  useEffect(() => {
    getEvents().then((events) => setCurrentEvent(events.find((event) => event.is_active) ?? events[0] ?? null)).catch(() => undefined);
  }, []);
  const cards = user.role === "admin" ? [
    ["◈", "Crear evento", "Organiza un nuevo hackathon para la comunidad.", "events", "Gestionar eventos"],
    ["▦", "Gestionar proyectos", "Revisa y administra las ideas inscritas.", "projects", "Ver proyectos"],
  ] : user.role === "participant" ? [
    ["◈", "Explora eventos", "Descubre el próximo reto y empieza a crear.", "events", "Ver eventos"],
    ["▦", "Tu proyecto", "Comparte tu idea y revisa cómo va.", "my-project", "Ver mi proyecto"],
  ] : [["✦", "Evalúa proyectos", "Tu criterio impulsa a los próximos ganadores.", "score", "Comenzar evaluación"], ["▦", "Proyectos inscritos", "Explora las ideas de la comunidad.", "projects", "Ver proyectos"]];
  return <section className="page"><div className="welcome"><div><p className="eyebrow">EVENTO ACTUAL</p><h1>Hola, {user.name.split(" ")[0]} <span className="wave">✦</span></h1><p className="muted">{currentEvent?.name ?? "El evento de la comunidad"} · Todo lo que necesitas para crear.</p></div><div className="role-pill">{roleLabels[user.role]}</div></div><div className="stat-grid"><div className="stat-card accent"><span>EVENTO ACTUAL</span><strong>{currentEvent?.name ?? "Cargando evento..."}</strong><small>{currentEvent ? `${new Date(currentEvent.start_date).toLocaleDateString("es")} — ${new Date(currentEvent.end_date).toLocaleDateString("es")}` : "Próximamente"}</small></div><div className="stat-card"><span>ESTADO DE LA PLATAFORMA</span><strong><i className="status-dot" /> Operativa</strong><small>Todos los sistemas funcionando</small></div><div className="stat-card"><span>TU NIVEL</span><strong>{user.role === "jury" ? "Jurado experto" : user.role === "admin" ? "Administrador" : "Creador"}</strong><small>Construye tu trayectoria</small></div></div><div className="section-heading"><div><p className="eyebrow">EMPIEZA AQUÍ</p><h2>Tu workspace, a tu manera.</h2></div></div><div className="action-grid">{cards.map(([icon, title, text, target, action]) => <div className="action-card" key={title}><span className="action-icon">{icon}</span><h3>{title}</h3><p>{text}</p><button className="text-button" onClick={() => setView(target as View)}>{action} <span>→</span></button></div>)}</div></section>;
}

function EventsView({ user, notify }: { user: User; notify: (message: string) => void }) {
  const [events, setEvents] = useState<Event[]>([]);
  const [showForm, setShowForm] = useState(user.role === "admin");
  const [showProjectForm, setShowProjectForm] = useState(user.role === "participant");
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [hasProject, setHasProject] = useState(false);
  const [topicsFile, setTopicsFile] = useState<File | null>(null);
  const [accessCode, setAccessCode] = useState("");
  const [joinedEventId, setJoinedEventId] = useState<string | null>(null);
  const load = () => (user.role === "admin" ? getAdminEvents() : getEvents()).then(setEvents).catch((error) => notify(error.message));
  useEffect(() => { void load(); }, []);
  useEffect(() => {
    const eventForParticipant = joinedEventId
      ? events.find((event) => event.id === joinedEventId)
      : events[0];
    if (user.role === "participant" && eventForParticipant) {
      getMyAssignment(eventForParticipant.id).then(setAssignment).catch(() => setAssignment(null));
      getMyProjects().then((projects) => setHasProject(projects.length > 0)).catch(() => undefined);
    }
  }, [events, joinedEventId, user.role]);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    try {
      await createEvent({ name: String(data.get("name")), slug: String(data.get("slug")), description: String(data.get("description") || ""), start_date: String(data.get("start_date")), end_date: String(data.get("end_date")), is_active: true });
      notify("Evento creado correctamente"); setShowForm(false); load();
    } catch (error) { notify(error instanceof Error ? error.message : "No se pudo crear"); }
  };
  const currentEvent = (joinedEventId
    ? events.find((event) => event.id === joinedEventId)
    : events.find((event) => event.is_active) ?? events[0]) ?? null;
  const createProjectFromForm = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!currentEvent) {
      notify("No hay un evento activo disponible.");
      return;
    }
    const data = new FormData(event.currentTarget);
    try {
      await createProject({
        event_id: currentEvent.id,
        title: String(data.get("title")),
        description: String(data.get("description")),
        repository_url: data.get("repository_url") ? String(data.get("repository_url")) : undefined,
        demo_url: String(data.get("demo_url")),
      });
      notify("Proyecto creado correctamente");
      setShowProjectForm(false);
      setHasProject(true);
    } catch (error) {
      notify(error instanceof Error ? error.message : "No se pudo crear el proyecto");
    }
  };
  const importTopics = async () => {
    if (!currentEvent || !topicsFile) {
      notify("Selecciona un evento y un archivo de temáticas.");
      return;
    }
    try {
      const content = await topicsFile.text();
      const parsed: unknown = topicsFile.name.toLowerCase().endsWith(".txt")
        ? content.split(/\r?\n/).filter(Boolean).map((line) => {
            const [name, slug, description = ""] = line.split("|").map((part) => part.trim());
            return { name, slug, description };
          })
        : JSON.parse(content);
      const topics = Array.isArray(parsed)
        ? parsed
        : parsed && typeof parsed === "object" && "topics" in parsed
          ? (parsed as { topics: unknown }).topics
          : null;
      if (!Array.isArray(topics) || topics.some((topic) => !topic || typeof topic !== "object" || typeof (topic as { name?: unknown }).name !== "string" || typeof (topic as { slug?: unknown }).slug !== "string")) {
        throw new Error("Formato inválido. Usa JSON con una lista o TXT con nombre|slug|descripción.");
      }
      await uploadTopics(currentEvent.id, topics as Array<{ name: string; slug: string; description?: string }>);
      notify(`${topics.length} temáticas cargadas correctamente.`);
      setTopicsFile(null);
    } catch (error) {
      notify(error instanceof Error ? error.message : "No se pudieron cargar las temáticas.");
    }
  };
  const join = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    try {
      const result = await joinEvent(accessCode.trim());
      setEvents((current) => current.some((item) => item.id === result.event.id)
        ? current
        : [...current, result.event]);
      setJoinedEventId(result.event.id);
      setAssignment(result.assignment);
      setAccessCode("");
      window.dispatchEvent(new Event("assignment-updated"));
      notify(`Te uniste a ${result.event.name}. Temática asignada: ${result.assignment.topic.name}`);
    } catch (error) {
      notify(error instanceof Error ? error.message : "No se pudo unir al evento.");
    }
  };
  const visibleEvents = user.role === "admin" ? events : currentEvent ? [currentEvent] : [];
  return <section className="page"><PageHeader eyebrow="EVENTO ACTUAL" title={currentEvent?.name ?? "Evento"} description="Únete con el código que te entregue la organización." action={<div className="header-actions">{user.role === "admin" && <button className="primary-button" onClick={() => setShowForm(!showForm)}>+ Nuevo evento</button>}</div>} />{user.role === "participant" && !assignment && <form className="inline-form" onSubmit={join}><input value={accessCode} onChange={(event) => setAccessCode(event.target.value)} required placeholder="Código del evento" /><button className="primary-button">Unirme y recibir temática</button></form>}{assignment && currentEvent && <div className="project-create-form"><p className="eyebrow">TU PARTICIPACIÓN</p><h2>{currentEvent.name}</h2><p>{currentEvent.description || "Game Jam en curso"}</p><div className="selected-event"><strong>Tu temática asignada</strong><h3>{assignment.topic.name}</h3><p>{assignment.topic.description || "Desarrolla tu nivel alrededor de este concepto técnico."}</p></div>{!hasProject && <button className="primary-button" onClick={() => setShowProjectForm(!showProjectForm)}>{showProjectForm ? "Cerrar formulario" : "Crear mi proyecto"}</button>}</div>}{user.role === "admin" && currentEvent && <div className="project-create-form"><h3>Cargar temáticas para {currentEvent.name}</h3><p className="selected-event">Código de acceso para mostrar en el evento: <strong>{currentEvent.access_code ?? "Disponible en la administración"}</strong></p><p className="muted">JSON: una lista de objetos <code>name</code>, <code>slug</code> y <code>description</code>. TXT: <code>nombre|slug|descripción</code>, una temática por línea.</p><div className="form-grid"><input type="file" accept=".json,.txt,application/json,text/plain" onChange={(event) => setTopicsFile(event.target.files?.[0] ?? null)} /><button className="primary-button" type="button" disabled={!topicsFile} onClick={importTopics}>Cargar temáticas</button></div></div>}{user.role === "participant" && !assignment && <div className="selected-event">Ingresa el código del evento para recibir tu temática automáticamente.</div>}{showProjectForm && (user.role === "participant" || user.role === "admin") && <form className="project-create-form" onSubmit={createProjectFromForm}><h3>Nuevo proyecto</h3>{currentEvent && <p className="selected-event">Participando en: <strong>{currentEvent.name}</strong></p>}<div className="form-grid"><input name="title" required maxLength={150} placeholder="Título del proyecto" /><textarea name="description" required placeholder="Describe tu idea" /><input name="repository_url" type="url" placeholder="URL del repositorio (opcional)" /><input name="demo_url" type="url" required placeholder="URL pública de Itch.io" /></div><button className="primary-button" disabled={!currentEvent}>Guardar proyecto</button></form>}{showForm && user.role === "admin" && <form className="inline-form" onSubmit={submit}><input name="name" required placeholder="Nombre del evento" /><input name="slug" required placeholder="slug-del-evento" /><input name="start_date" required type="datetime-local" /><input name="end_date" required type="datetime-local" /><input name="description" placeholder="Descripción breve" /><button className="primary-button">Crear evento</button></form>}<div className="event-list">{visibleEvents.length === 0 ? <Empty text="No hay un evento activo disponible." /> : visibleEvents.map((event) => <article className="event-card" key={event.id}><div className="date-block"><strong>{new Date(event.start_date).toLocaleDateString("es", { day: "2-digit" })}</strong><span>{new Date(event.start_date).toLocaleDateString("es", { month: "short" }).toUpperCase()}</span></div><div className="event-info"><div className="event-title-row"><h3>{event.name}</h3><span className={event.is_active ? "badge green" : "badge"}>{event.is_active ? "Activo" : "Cerrado"}</span></div><p>{event.description || "Un nuevo espacio para construir ideas extraordinarias."}</p><small>{new Date(event.start_date).toLocaleString("es")} — {new Date(event.end_date).toLocaleString("es")}</small>{user.role === "admin" && <div className="header-actions"><button className="text-button" onClick={() => setEventStatus(event.id, !event.is_active).then(load).catch((error) => notify(error.message))}>{event.is_active ? "Desactivar" : "Activar"}</button><button className="text-button" onClick={() => { if (window.confirm("¿Eliminar este evento?")) deleteEvent(event.id).then(load).catch((error) => notify(error.message)); }}>Eliminar</button></div>}</div><span className="arrow">→</span></article>)}</div></section>;
}

function ProjectsView({ user, notify }: { user: User; notify: (message: string) => void }) {
  const [projects, setProjects] = useState<Project[]>([]);
  useEffect(() => { getProjects().then(setProjects).catch((error) => notify(error.message)); }, []);
  return <section className="page"><PageHeader eyebrow="PORTAFOLIO" title="Proyectos" description={user.role === "jury" ? "Explora las ideas que esperan tu criterio." : "Vista general de todas las creaciones."} /><div className="project-grid">{projects.length === 0 ? <Empty text="Aún no hay proyectos para mostrar." /> : projects.map((project) => <article className="project-card" key={project.id}><div className="project-cover"><span>PROJECT / {project.id.slice(0, 4).toUpperCase()}</span><strong>{project.title.slice(0, 1)}</strong></div><div className="project-content"><div className="project-title"><h3>{project.title}</h3><span>↗</span></div><p>{project.description}</p><div className="project-footer"><small>Evento {project.event_id.slice(0, 8)}...</small>{project.repository_url && <a href={project.repository_url} target="_blank" rel="noreferrer">Repositorio ↗</a>}</div></div></article>)}</div></section>;
}

function MyProjectView({ notify }: { notify: (message: string) => void }) {
  const [projects, setProjects] = useState<MyProject[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMyProjects()
      .then(setProjects)
      .catch((error) => notify(error instanceof Error ? error.message : "No se pudo cargar tu proyecto"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="page">
      <PageHeader
        eyebrow="MI ESPACIO"
        title="Mi proyecto"
        description="Aquí puedes ver tu proyecto y las opiniones de los jurados."
      />
      {loading ? <div className="empty"><p>Cargando tu proyecto...</p></div> : projects.length === 0 ? (
        <div className="friendly-empty">
          <span className="friendly-emoji">✦</span>
          <h2>Aún no tienes un proyecto</h2>
          <p>Ve a Eventos y crea tu proyecto. Cuando los jurados lo revisen, aquí verás sus calificaciones.</p>
        </div>
      ) : projects.map((project) => (
        <article className="my-project-card" key={project.id}>
          <div className="my-project-head">
            <div>
              <span className="eyebrow">TU CREACIÓN</span>
              <h2>{project.title}</h2>
              <p>{project.description}</p>
            </div>
            <span className="project-heart">♡</span>
          </div>
          <div className="simple-links">
            <a href={project.repository_url ?? "#"} target="_blank" rel="noreferrer">Ver repositorio ↗</a>
            <a href={project.demo_url ?? "#"} target="_blank" rel="noreferrer">Ver demo ↗</a>
          </div>
          <div className="feedback-heading">
            <div><span className="eyebrow">RESULTADOS</span><h3>Así va tu proyecto</h3></div>
            {project.evaluations.length > 0 && <strong className="big-score">{(project.evaluations.reduce((sum, item) => sum + Number(item.total_score), 0) / project.evaluations.length).toFixed(1)} <small>/ 5</small></strong>}
          </div>
          {project.evaluations.length === 0 ? (
            <div className="pending-feedback"><span>◌</span><div><strong>Estamos esperando a los jurados</strong><p>Cuando alguien califique tu proyecto, podrás ver aquí cada resultado.</p></div></div>
          ) : (
            <div className="evaluation-list">
              {project.evaluations.map((evaluation, index) => (
                <div className="evaluation-card" key={evaluation.id}>
                  <div className="evaluation-label"><span>Evaluación {index + 1}</span><strong>{Number(evaluation.total_score).toFixed(1)} <small>/ 5</small></strong></div>
                  <ScoreBar label="Investigación y enfoque técnico (30%)" value={Number(evaluation.criterion_one_score)} />
                  <ScoreBar label="Traducción mecánica (30%)" value={Number(evaluation.criterion_two_score)} />
                  <ScoreBar label="Jugabilidad y experiencia web (25%)" value={Number(evaluation.criterion_three_score)} />
                  <ScoreBar label="Presentación flash (15%)" value={Number(evaluation.criterion_four_score)} />
                </div>
              ))}
            </div>
          )}
        </article>
      ))}
    </section>
  );
}

function ScoreBar({ label, value }: { label: string; value: number }) {
  return <div className="score-bar-row"><span>{label}</span><div className="score-track"><i style={{ width: `${value * 20}%` }} /></div><strong>{value.toFixed(1)}</strong></div>;
}

function ScoreView({ notify }: { notify: (message: string) => void }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<Project | null>(null);
  const [scores, setScores] = useState([5, 5, 5, 5]);
  useEffect(() => { getProjects().then(setProjects).catch((error) => notify(error.message)); }, []);
  const total = useMemo(() => scores[0] * 0.3 + scores[1] * 0.3 + scores[2] * 0.25 + scores[3] * 0.15, [scores]);
  const submit = async (event: FormEvent) => { event.preventDefault(); if (!selected) return; try { await evaluateProject(selected.id, { criterion_one_score: scores[0], criterion_two_score: scores[1], criterion_three_score: scores[2], criterion_four_score: scores[3] }); notify("Evaluación guardada"); setSelected(null); } catch (error) { notify(error instanceof Error ? error.message : "No se pudo guardar"); } };
  return <section className="page"><PageHeader eyebrow="CRITERIO & IMPACTO" title="Evaluar proyectos" description="Tu mirada puede convertir una buena idea en la próxima gran historia." />{selected ? <form className="score-form" onSubmit={submit}><button type="button" className="back-button" onClick={() => setSelected(null)}>← Volver a proyectos</button><h2>{selected.title}</h2><p>{selected.description}</p>{["Investigación y enfoque técnico (30%)", "Traducción mecánica del problema (30%)", "Jugabilidad y experiencia web (25%)", "Presentación flash en vivo (15%)"].map((label, index) => <label key={label} className="score-row"><span>{label}<small>Califica de 1.0 a 5.0</small></span><input type="number" min="1" max="5" step="0.1" value={scores[index]} onChange={(event) => setScores(scores.map((score, i) => i === index ? Number(event.target.value) : score))} /></label>)}<div className="score-total"><span>Puntaje ponderado</span><strong>{total.toFixed(2)} <small>/ 5</small></strong></div><button className="primary-button wide">Guardar evaluación →</button></form> : <div className="score-project-list">{projects.length === 0 ? <Empty text="No hay proyectos pendientes." /> : projects.map((project, index) => <button className="score-project" key={project.id} onClick={() => setSelected(project)}><span className="rank">{String(index + 1).padStart(2, "0")}</span><span><strong>{project.title}</strong><small>{project.description}</small></span><span className="arrow">→</span></button>)}</div>}</section>;
}

function WinnersView({ notify }: { notify: (message: string) => void }) {
  const [winners, setWinners] = useState<Winner[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getWinners()
      .then(setWinners)
      .catch((error) => notify(error instanceof Error ? error.message : "No se pudieron cargar los ganadores"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <section className="page">
      <PageHeader
        eyebrow="RESULTADOS OFICIALES"
        title="Ganadores"
        description="Ranking automático por categoría usando el promedio de las evaluaciones."
      />
      {loading ? <div className="empty"><p>Cargando resultados...</p></div> : (
        <div className="winner-grid">
          {winners.map((winner) => (
            <article className="winner-card" key={winner.category}>
              <span className="winner-trophy">{winner.emoji}</span>
              <span className="eyebrow">{winner.category}</span>
              <h2>{winner.project?.title ?? "Sin ganador todavía"}</h2>
              <p>{winner.project ? winner.description : "Se necesita al menos una evaluación para definir esta categoría."}</p>
              {winner.score !== null && <strong className="winner-score">{Number(winner.score).toFixed(2)} <small>/ 5</small></strong>}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function RulesView() {
  const criteria = [
    ["01", "Investigación y enfoque técnico (30%)", "Comprensión y demostración del concepto técnico asignado."],
    ["02", "Traducción mecánica del problema (30%)", "Conversión del concepto en una mecánica divertida e intuitiva."],
    ["03", "Jugabilidad y experiencia web (25%)", "Estabilidad, controles y respuesta del juego en el navegador."],
    ["04", "Presentación flash en vivo (15%)", "Claridad y seguridad de la exposición de dos minutos."],
  ];
  const categories = [
    ["🏆", "Mejor Videojuego", "Mayor promedio en el puntaje total acumulado de todas las categorías.", "Premio principal"],
    ["✨", "Juego Más Creativo", "Mayor promedio en creatividad, innovación y traducción mecánica del problema técnico asignado.", "Premio especial"],
    ["🎮", "Mejor Experiencia de Juego", "Mayor promedio en jugabilidad, diversión e interactividad.", "Premio especial"],
    ["🎨", "Mejor Diseño", "Mayor promedio en diseño, estética y coherencia visual del entorno web.", "Premio especial"],
    ["⚙️", "Mejor Ejecución Técnica y Web", "Mayor promedio en ejecución técnica y estabilidad web, incluyendo despliegue en Itch.io.", "Premio especial"],
  ];

  return (
    <section className="page rules-page">
      <PageHeader
        eyebrow="GUÍA DEL EVENTO"
        title="Reglas y criterios"
        description="Todo lo que necesitas saber para participar y entender cómo se evaluará tu juego."
      />
      <div className="rules-hero">
        <div>
          <span className="eyebrow">GAME-JAM-AWS-SALLE</span>
          <h2>Construye. Juega. Comparte.</h2>
          <p>Una jam presencial, individual y enfocada en crear experiencias web increíbles.</p>
        </div>
        <span className="rules-hero-icon">✦</span>
      </div>

      <div className="rules-section">
        <div className="rules-section-heading">
          <span className="eyebrow">CÓMO FUNCIONA</span>
          <h2>Reglas principales</h2>
        </div>
        <div className="rules-list">
          <article className="rule-item"><strong>01</strong><div><h3>Participación individual</h3><p>Cada participante crea su propio videojuego desde cero durante el tiempo establecido.</p></div></article>
          <article className="rule-item"><strong>02</strong><div><h3>Videojuegos web</h3><p>El juego debe funcionar directamente en el navegador mediante tecnologías web.</p></div></article>
          <article className="rule-item"><strong>03</strong><div><h3>Herramientas libres</h3><p>Puedes usar cualquier framework, motor, librería o herramienta de Inteligencia Artificial.</p></div></article>
          <article className="rule-item"><strong>04</strong><div><h3>Recursos y créditos</h3><p>Los assets y recursos externos deben tener permisos de uso y aparecer en los créditos.</p></div></article>
        </div>
      </div>

      <div className="rules-section">
        <div className="rules-section-heading">
          <span className="eyebrow">EVALUACIÓN</span>
          <h2>¿Cómo se califica?</h2>
          <p>Cada criterio recibe una nota de <strong>1.0 a 5.0</strong>. El resultado final es ponderado sobre <strong>5.0</strong>.</p>
        </div>
        <div className="criteria-grid">
          {criteria.map(([number, title, description]) => (
            <article className="criterion-card" key={title}>
              <span className="criterion-number">{number}</span>
              <h3>{title}</h3>
              <p>{description}</p>
              <div className="criterion-scale"><span>1</span><i /><span>5</span></div>
            </article>
          ))}
        </div>
      </div>

      <div className="rules-section">
        <div className="rules-section-heading">
          <span className="eyebrow">RECONOCIMIENTOS</span>
          <h2>Categorías y premios</h2>
        </div>
        <div className="categories-grid">
          {categories.map(([icon, title, description, label]) => (
            <article className="category-card" key={title}>
              <span className="category-icon">{icon}</span>
              <span className="badge">{label}</span>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </div>

      <div className="rules-note">
        <span>ⓘ</span>
        <p>En caso de empate, se prioriza el proyecto registrado primero y luego su identificador. Los resultados oficiales los publica la organización.</p>
      </div>
    </section>
  );
}

function PageHeader({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) { return <div className="page-header"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p className="muted">{description}</p></div>{action}</div>; }
function Empty({ text }: { text: string }) { return <div className="empty"><span>◌</span><p>{text}</p></div>; }

export default App;
