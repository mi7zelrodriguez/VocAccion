# Grafo de VocAcción

Generado con `python scripts/exportar_grafo.py` desde el grafo compilado
(`build_graph`, `get_graph(xray=True)`, incluidos los subgrafos de los especialistas).
No editar a mano: `backend/tests/test_grafo.py` falla si no coincide.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	entrada(entrada)
	percibir(percibir)
	integrador(integrador)
	evaluar_prolog(evaluar_prolog)
	presentacion(presentacion)
	redactor(redactor)
	__end__([<p>__end__</p>]):::last
	__start__ --> entrada;
	agente_contexto\3aproponer -.-> agente_habilidades\3aextraer;
	agente_contexto\3aproponer -.-> agente_intereses\3aextraer;
	agente_contexto\3aproponer -.-> integrador;
	agente_habilidades\3aproponer -.-> agente_contexto\3aextraer;
	agente_habilidades\3aproponer -.-> agente_intereses\3aextraer;
	agente_habilidades\3aproponer -.-> integrador;
	agente_intereses\3aproponer -.-> agente_contexto\3aextraer;
	agente_intereses\3aproponer -.-> agente_habilidades\3aextraer;
	agente_intereses\3aproponer -.-> integrador;
	entrada -.-> agente_contexto\3aextraer;
	entrada -.-> agente_habilidades\3aextraer;
	entrada -.-> agente_intereses\3aextraer;
	entrada -.-> integrador;
	entrada -.-> percibir;
	evaluar_prolog --> presentacion;
	integrador -.-> evaluar_prolog;
	integrador -.-> redactor;
	percibir -.-> agente_contexto\3aextraer;
	percibir -.-> agente_habilidades\3aextraer;
	percibir -.-> agente_intereses\3aextraer;
	percibir -.-> integrador;
	presentacion --> redactor;
	redactor --> __end__;
	subgraph agente_intereses
	agente_intereses\3aextraer(extraer)
	agente_intereses\3avalidar(validar)
	agente_intereses\3arazonar_prolog(razonar_prolog)
	agente_intereses\3aproponer(proponer)
	agente_intereses\3aextraer --> agente_intereses\3avalidar;
	agente_intereses\3arazonar_prolog --> agente_intereses\3aproponer;
	agente_intereses\3avalidar --> agente_intereses\3arazonar_prolog;
	end
	subgraph agente_habilidades
	agente_habilidades\3aextraer(extraer)
	agente_habilidades\3avalidar(validar)
	agente_habilidades\3arazonar_prolog(razonar_prolog)
	agente_habilidades\3aproponer(proponer)
	agente_habilidades\3aextraer --> agente_habilidades\3avalidar;
	agente_habilidades\3arazonar_prolog --> agente_habilidades\3aproponer;
	agente_habilidades\3avalidar --> agente_habilidades\3arazonar_prolog;
	end
	subgraph agente_contexto
	agente_contexto\3aextraer(extraer)
	agente_contexto\3avalidar(validar)
	agente_contexto\3arazonar_prolog(razonar_prolog)
	agente_contexto\3aproponer(proponer)
	agente_contexto\3aextraer --> agente_contexto\3avalidar;
	agente_contexto\3arazonar_prolog --> agente_contexto\3aproponer;
	agente_contexto\3avalidar --> agente_contexto\3arazonar_prolog;
	end
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
