-- Rodovias mais letais (mortes por 100 acidentes)
SELECT 'BR-' || br || ' ' || uf AS rodovia, COUNT(*) AS acidentes, SUM(mortos) AS mortos,
       ROUND(100.0 * SUM(mortos) / COUNT(*), 1) AS mortos_por_100_acidentes
FROM acidente
WHERE 1=1 [[AND {{uf}}]] [[AND {{br}}]] [[AND {{data}}]]
GROUP BY br, uf
HAVING COUNT(*) >= 500
ORDER BY mortos_por_100_acidentes DESC LIMIT 10;
