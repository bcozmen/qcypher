MATCH (n:{label} {id: $id})
DELETE n
RETURN count(*) AS deleted
