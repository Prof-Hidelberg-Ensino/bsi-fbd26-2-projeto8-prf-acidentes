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
@Table(name = "causa")
@Data
public class Causa {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_causa")
    Long id;

    @Column(name = "descricao")
    String descricao;

    @OneToMany(mappedBy = "causa")
    private List<AcidenteTemCausa> causas;
}
