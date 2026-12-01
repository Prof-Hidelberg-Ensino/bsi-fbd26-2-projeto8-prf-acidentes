-- Noite x demais fases do dia
SELECT CASE WHEN fase_dia ILIKE 'plena noite' THEN 'Plena noite'
            ELSE 'Demais fases do dia' END AS fase,
       COUNT(*) AS acidentes,
       ROUND(100.0 * SUM(mortos) / COUNT(*), 1) AS mortos_por_100_acidentes
FROM acidente
WHERE 1=1 [[AND {{uf}}]] [[AND {{br}}]] [[AND {{data}}]]
GROUP BY 1
ORDER BY 1;
