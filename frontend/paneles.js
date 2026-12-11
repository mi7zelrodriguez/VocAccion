// Paneles: barra izquierda (plegable; menú ☰ en móvil), perfil (plegable; hoja inferior en
// móvil) y cambio de modo claro/oscuro recordado en este navegador.

const ESCRITORIO = window.matchMedia("(min-width: 64rem)");
// Por debajo de 1400px de ancho el perfil empieza plegado (se abre con "Tu perfil").
const PERFIL_PLEGADO_AL_INICIO = window.matchMedia("(max-width: 1399.98px)");
const OSCURO_DEL_SISTEMA = window.matchMedia("(prefers-color-scheme: dark)");
const CLAVE_TEMA = "vocaccion.tema";

export function crearPaneles(ui) {
  let origenFoco = null;
  const clases = ui.marco.classList;
  if (PERFIL_PLEGADO_AL_INICIO.matches) clases.add("perfil-plegado");

  const barraVisible = () => (ESCRITORIO.matches ? !clases.contains("barra-plegada") : clases.contains("barra-abierta"));
  const perfilVisible = () => (ESCRITORIO.matches ? !clases.contains("perfil-plegado") : clases.contains("perfil-abierto"));

  function sincronizar() {
    const barra = barraVisible();
    const perfil = perfilVisible();
    ui.btnMenu.setAttribute("aria-expanded", String(barra));
    ui.btnMenu.hidden = ESCRITORIO.matches && barra;
    ui.btnPlegarBarra.setAttribute("aria-label", ESCRITORIO.matches ? "Plegar el menú" : "Cerrar el menú");
    ui.btnPerfil.setAttribute("aria-expanded", String(perfil));
    ui.btnPerfil.hidden = ESCRITORIO.matches && perfil;
    ui.btnCerrarPerfil.setAttribute("aria-label", ESCRITORIO.matches ? "Plegar tu perfil" : "Cerrar tu perfil");
    ui.velo.hidden = ESCRITORIO.matches || !(barra || perfil);
  }

  function abrirMovil(clase, otra, destino) {
    origenFoco = document.activeElement;
    clases.remove(otra);
    clases.add(clase);
    sincronizar();
    destino.focus();
  }

  function cerrarMovil() {
    const habiaAbierto = clases.contains("barra-abierta") || clases.contains("perfil-abierto");
    clases.remove("barra-abierta", "perfil-abierto");
    sincronizar();
    if (habiaAbierto) origenFoco?.focus();
    origenFoco = null;
  }

  function alternarBarra() {
    if (ESCRITORIO.matches) {
      clases.toggle("barra-plegada");
      sincronizar();
      (barraVisible() ? ui.btnPlegarBarra : ui.btnMenu).focus();
    } else if (clases.contains("barra-abierta")) {
      cerrarMovil();
    } else {
      abrirMovil("barra-abierta", "perfil-abierto", ui.btnPlegarBarra);
    }
  }

  function alternarPerfil() {
    if (ESCRITORIO.matches) {
      clases.toggle("perfil-plegado");
      sincronizar();
      (perfilVisible() ? ui.btnCerrarPerfil : ui.btnPerfil).focus();
    } else if (clases.contains("perfil-abierto")) {
      cerrarMovil();
    } else {
      abrirMovil("perfil-abierto", "barra-abierta", ui.btnCerrarPerfil);
    }
  }

  // --- Modo claro u oscuro ---

  const temaActual = () => document.documentElement.getAttribute("data-tema")
    ?? (OSCURO_DEL_SISTEMA.matches ? "oscuro" : "claro");

  function pintarTema() {
    const oscuro = temaActual() === "oscuro";
    ui.btnTema.textContent = oscuro ? "◐ Usar modo claro" : "◑ Usar modo oscuro";
    ui.btnTema.setAttribute("aria-pressed", String(oscuro));
  }

  function cambiarTema() {
    const nuevo = temaActual() === "oscuro" ? "claro" : "oscuro";
    document.documentElement.setAttribute("data-tema", nuevo);
    try {
      window.localStorage.setItem(CLAVE_TEMA, nuevo);
    } catch {
      // Sin almacenamiento disponible, el modo dura hasta recargar.
    }
    pintarTema();
  }

  ui.btnMenu.addEventListener("click", alternarBarra);
  ui.btnPlegarBarra.addEventListener("click", alternarBarra);
  ui.btnPerfil.addEventListener("click", alternarPerfil);
  ui.btnCerrarPerfil.addEventListener("click", alternarPerfil);
  ui.velo.addEventListener("click", cerrarMovil);
  ui.btnTema.addEventListener("click", cambiarTema);
  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && !ESCRITORIO.matches) cerrarMovil();
  });
  ESCRITORIO.addEventListener("change", () => {
    clases.remove("barra-abierta", "perfil-abierto");
    sincronizar();
  });
  OSCURO_DEL_SISTEMA.addEventListener("change", pintarTema);
  sincronizar();
  pintarTema();

  return { cerrarMovil };
}
