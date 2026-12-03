package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "rodovia")
@Data
public class Rodovia {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_rodovia", nullable = false)
    private Long id;

    @Column(name = "br", nullable = false)
    private int br;

    @Column(name = "km_inicial")
    private BigDecimal kmInicial;

    @Column(name = "km_final")
    private BigDecimal kmFinal;

    // Relacionamento (1,1) - (1, n)
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "sigla", nullable = false)
    private UF uf;

    @OneToMany(mappedBy = "rodovia")
    private List<LocalOcorrencia> locaisDeOcorrencia;
}
