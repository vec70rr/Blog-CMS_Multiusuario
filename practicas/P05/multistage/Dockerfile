# Etapa 1: compila un binario estático.
FROM golang:1.23-alpine AS build
WORKDIR /src
COPY go.mod main.go ./
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o /hola .

# Etapa 2: solo el binario sobre distroless (sin shell ni gestor de paquetes), como usuario no root.
FROM gcr.io/distroless/static-debian12:nonroot
LABEL practica=P05
COPY --from=build /hola /hola
EXPOSE 8080
ENTRYPOINT ["/hola"]
