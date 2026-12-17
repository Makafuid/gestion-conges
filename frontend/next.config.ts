import type { NextConfig } from "next";

const configuration: NextConfig = {
  // run.py sert l'interface sur 127.0.0.1 : on autorise aussi "localhost" pour que les
  // ressources de développement se chargent quelle que soit l'adresse saisie.
  allowedDevOrigins: ["127.0.0.1", "localhost"],
  poweredByHeader: false,
  devIndicators: false,
};

export default configuration;