package prf.prf.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.repository.NoRepositoryBean;
import org.springframework.stereotype.Repository;
import prf.prf.entities.UF;

import java.util.List;


/**
 * Precisa fazer modificaçção de métodos de insert, delete e update (proibidos)
 */
@Repository
public interface UFRepository extends JpaRepository<UF, String> {

}
