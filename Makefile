.DEFAULT_GOAL := help

COMPOSE ?= docker compose

.PHONY: help up down clean fclean build rebuild logs ps config

help:
	@printf '%s\n' 'make up       Build and start VeriClaim in the background' \
		'make down     Stop and remove the Compose containers' \
		'make clean    Remove the project containers and network' \
		'make fclean   Also remove locally built project images' \
		'make build    Build images without starting services' \
		'make rebuild  Rebuild images without cache and start services' \
		'make logs     Follow frontend and backend logs' \
		'make ps       Show service status' \
		'make config   Validate the Compose configuration'

up:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

clean: down

fclean:
	$(COMPOSE) down --rmi local

build:
	$(COMPOSE) build

rebuild:
	$(COMPOSE) build --no-cache
	$(COMPOSE) up -d

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

config:
	$(COMPOSE) config --quiet
