-- Trechos críticos (faixas de 10 km)
SELECT 'BR-' || br || ' ' || uf || ' km ' || (FLOOR(km/10)*10)::int AS trecho,
       COUNT(*) AS acidentes, SUM(mortos) AS mortos
FROM acidente
WHERE km IS NOT NULL [[AND {{uf}}]] [[AND {{br}}]] [[AND {{data}}]]
GROUP BY br, uf, FLOOR(km/10) ORDER BY acidentes DESC LIMIT 15;
