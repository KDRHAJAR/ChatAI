#!/bin/bash

echo "🚀 Démarrage du système RAG..."

# Vérifier que Docker est installé
if ! command -v docker &> /dev/null; then
    echo "❌ Docker n'est pas installé. Veuillez l'installer d'abord."
    exit 1
fi

# Vérifier que Docker Compose est disponible
if ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose n'est pas disponible. Vérifiez votre installation Docker Desktop."
    exit 1
fi

# Vérifier le fichier .env
if [ ! -f .env ]; then
    echo "❌ Fichier .env manquant. Copiez .env.example vers .env et configurez vos clés API."
    exit 1
fi

# Construire et démarrer les services
echo "📦 Construction des images Docker..."
docker compose build

echo "🎬 Démarrage des services..."
docker compose up -d

echo "⏳ Attente que les services soient prêts..."
sleep 30

# Vérifier que les services sont en cours d'exécution
echo "🔍 Vérification de l'état des services..."
docker compose ps

echo ""
echo "✅ Système RAG démarré!"
echo ""
echo "📋 URLs disponibles:"
echo "   • Backend API: http://localhost:8000"
echo "   • API Documentation: http://localhost:8000/docs"
echo "   • Qdrant Dashboard: http://localhost:6333/dashboard"
echo ""
echo "🔧 Commandes utiles:"
echo "   • Voir les logs: docker compose logs -f"
echo "   • Arrêter: docker compose down"
echo "   • Redémarrer: docker compose restart"
