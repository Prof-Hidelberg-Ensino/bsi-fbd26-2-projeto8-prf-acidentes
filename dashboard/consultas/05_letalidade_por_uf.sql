-- Letalidade por UF
SELECT uf,
       ROUND(100.0 * SUM(mortos) / COUNT(*), 1) AS mortos_por_100_acidentes
FROM acidente
WHERE 1=1 [[AND {{br}}]] [[AND {{data}}]]
GROUP BY uf
ORDER BY mortos_por_100_acidentes DESC;
