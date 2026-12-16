-- Top 10 rodovias por número de acidentes
SELECT 'BR-' || br || ' ' || uf AS rodovia, COUNT(*) AS acidentes
FROM acidente
WHERE 1=1 [[AND {{uf}}]] [[AND {{br}}]] [[AND {{data}}]]
GROUP BY br, uf
ORDER BY acidentes DESC LIMIT 10;
