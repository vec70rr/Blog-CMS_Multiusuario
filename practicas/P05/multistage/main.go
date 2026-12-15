package main

import (
	"fmt"
	"net/http"
	"os"
)

func main() {
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		host, _ := os.Hostname()
		fmt.Fprintf(w, "Hola Mundo desde Go (contenedor %s)\n", host)
	})
	fmt.Println("escuchando en :8080")
	http.ListenAndServe(":8080", nil)
}
