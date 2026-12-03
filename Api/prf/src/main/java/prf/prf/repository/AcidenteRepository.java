package prf.prf.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import prf.prf.entities.Acidente;

@Repository
public interface AcidenteRepository extends JpaRepository<Acidente, Long> {
}
