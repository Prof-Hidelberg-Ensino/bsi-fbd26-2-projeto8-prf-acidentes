-- Causas dos acidentes noturnos
SELECT CASE WHEN causa_acidente IN ('Ingestão de Álcool', 'Ingestão de álcool pelo condutor')
            THEN 'Ingestão de álcool' ELSE causa_acidente END AS causa,
       COUNT(*) AS acidentes
FROM acidente
WHERE fase_dia ILIKE 'plena noite' [[AND {{uf}}]] [[AND {{br}}]] [[AND {{data}}]]
GROUP BY 1
ORDER BY acidentes DESC
LIMIT 10;
