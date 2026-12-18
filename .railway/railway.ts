import { defineRailway, project, service } from "railway/iac";
// This repository manages only its own resources in the environment. Other
// repositories export their own partial name.
// See https://docs.railway.com/infrastructure-as-code#multi-repo-projects
export const partial = "mindscribe";
export default defineRailway(() => {
  const mindscribe = service("mindscribe", {
    build: { buildEnvironment: "V3", builder: "DOCKERFILE", dockerfilePath: "Dockerfile" },
    healthcheck: "/api/v1/health",
    healthcheckTimeout: 180,
    replicas: { "ams": 1 },
  });

  return project("MindScribe", {
    variables: { managed: false },
    resources: [mindscribe],
  });
});
