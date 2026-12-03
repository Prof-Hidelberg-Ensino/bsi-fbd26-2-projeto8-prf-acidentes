package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;

import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "uf")
@Data
public class UF {

    @Id
    @Column(name = "sigla", nullable = false, columnDefinition = "CHAR(2)" , length = 2)
    private String sigla;

    @Column(name = "nome", nullable = false, length = 30)
    private String nome;

    @Column(name = "regiao", nullable = false, length = 12)
    private String regiao;

    @OneToMany(mappedBy = "uf")
    private List<Rodovia> rodovias;
}
